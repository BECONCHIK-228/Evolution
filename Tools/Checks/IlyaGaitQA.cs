// Copy into Assets/Editor in an isolated project copy. Run Unity -batchmode
// -executeMethod IlyaGaitQA.Run (without -quit). No scene is saved.
using System;
using System.Linq;
using System.Reflection;
using Panos.City;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

[InitializeOnLoad]
public static class IlyaGaitQA
{
    const string Key = "Panos.QA.IlyaGait";

    static IlyaGaitQA() => EditorApplication.update += CheckPlay;

    public static void Run()
    {
        if (!Application.isBatchMode) throw new InvalidOperationException("Run in batch mode only.");
        EditorSceneManager.NewScene(NewSceneSetup.EmptyScene, NewSceneMode.Single);
        SessionState.SetBool(Key, true);
        EditorApplication.EnterPlaymode();
    }

    static void CheckPlay()
    {
        if (!SessionState.GetBool(Key, false) || !EditorApplication.isPlaying || Time.frameCount < 3) return;
        SessionState.SetBool(Key, false);
        try
        {
            var floor = GameObject.CreatePrimitive(PrimitiveType.Cube);
            floor.transform.position = Vector3.down * .5f;
            floor.transform.localScale = new Vector3(100, 1, 100);
            var view = new GameObject("QA camera").AddComponent<Camera>();
            foreach (int hz in new[] { 30, 60, 120 }) Measure(view, hz);
            Debug.Log("ILYA_GAIT_PASS");
            EditorApplication.Exit(0);
        }
        catch (Exception e)
        {
            Debug.LogException(e);
            EditorApplication.Exit(1);
        }
    }

    static void Require(bool ok, string detail)
    {
        if (!ok) throw new InvalidOperationException(detail);
    }

    static void Measure(Camera view, int hz)
    {
        var actor = new GameObject("QA").AddComponent<CityThirdPerson>();
        var body = actor.transform;
        body.position = Vector3.up * .05f;
        actor.Initialize(view, 0);
        Physics.SyncTransforms();
        var bones = actor.GetComponentsInChildren<Transform>();
        Transform Bone(string name) => bones.Single(b => b.name == name);
        var left = Bone("foot.L");
        var right = Bone("foot.R");
        var digits = bones.Where(b => b.name.StartsWith("finger", StringComparison.Ordinal)).ToArray();
        Require(digits.Length == 30, "Finger joint count");
        var joints = new[] { "L", "R" }.Select(s => new[] { Bone("upperarm01."+s),
            Bone("lowerarm01."+s), Bone("wrist."+s) }).ToArray();
        var method = typeof(CityThirdPerson).GetMethod("Simulate", BindingFlags.NonPublic | BindingFlags.Instance);
        var tick = (Action<Vector3, bool, bool, float>)method.CreateDelegate(
            typeof(Action<Vector3, bool, bool, float>), actor);
        void Step(Vector3 dir, bool run = false, bool jump = false) => tick(dir, run, jump, 1f/hz);
        var f = Vector3.forward;
        for (int i = 0; i < hz; i++) Step(Vector3.zero);
        for (int i = 0; i < hz; i++) Step(f);
        var start = body.position;
        var rest = digits.Select(b => b.localRotation).ToArray();
        float[] changes = new float[digits.Length];
        float min = 180, max = 0;
        var feet = new[] { left, right };
        var thighs = new[] { Bone("upperleg01.L"), Bone("upperleg01.R") };
        var knees = new[] { Bone("lowerleg01.L"), Bone("lowerleg01.R") };
        var lastFlex = new float[2];
        var lastFlexDelta = new float[2];
        float maxFlexChange = 0, maxFlexAcceleration = 0;
        var rearTime = new float[2];
        var previous = feet.Select(b => b.position).ToArray();
        var lastDelta = new Vector3[2];
        float longest = 0, peakChange = 0;
        for (int i = 0; i < hz * 5; i++)
        {
            Step(f);
            for (int j = 0; j < feet.Length; j++)
            {
                var point = feet[j].position;
                var knee = knees[j].position;
                float angle = Vector3.Angle(knee - thighs[j].position, point - knee);
                float change = angle - lastFlex[j];
                if (i > 0) maxFlexChange = Mathf.Max(maxFlexChange, Mathf.Abs(change));
                if (i > 1) maxFlexAcceleration = Mathf.Max(maxFlexAcceleration, Mathf.Abs(change - lastFlexDelta[j]));
                lastFlex[j] = angle;
                lastFlexDelta[j] = change;
                rearTime[j] = body.position.z - point.z > .30f ? rearTime[j] + 1f/hz : 0;
                longest = Mathf.Max(longest, rearTime[j]);
                var delta = point - previous[j];
                if (i > 0) peakChange = Mathf.Max(peakChange, (delta - lastDelta[j]).magnitude * hz);
                previous[j] = point;
                lastDelta[j] = delta;
            }
            foreach (var arm in joints)
            {
                float flex = Vector3.Angle(arm[1].position-arm[0].position, arm[2].position-arm[1].position);
                min = Mathf.Min(min, flex);
                max = Mathf.Max(max, flex);
            }
            for (int j = 0; j < digits.Length; j++)
                changes[j] = Mathf.Max(changes[j], Quaternion.Angle(rest[j], digits[j].localRotation));
        }
        float pace = (body.position.z - start.z) / 5;
        Require(pace > 1.3f && pace < 1.53f && min >= 4 && max < 23, "Walk pace or elbow flexion");
        Require(changes.All(x => x > .25f), "Static finger joint");
        Debug.Log($"ILYA recovery {hz} Hz, longest rear interval {longest:F3}s, peak velocity change {peakChange:F3}m/s");
        Require(longest < .25f, "Delayed trailing foot");
        if (hz == 60) Require(peakChange < 1.2f, "Abrupt swing velocity");
        Debug.Log($"ILYA knees {hz} Hz, peak step {maxFlexChange:F2}°, second difference {maxFlexAcceleration:F2}°");
        if (hz == 60) Require(maxFlexChange < 8 && maxFlexAcceleration < 4, "Knee lock during walking");
        bool faced = false;
        int turningFrames = 0;
        for (int i = 0; i < 2 * hz; i++)
        {
            var before = body.position;
            var heading = body.forward;
            Step(-f);
            if (body.forward.z < -.9999f) faced = true;
            if (!faced) Require(body.position.z >= before.z - .0001f, "Reversed before facing");
            if (Vector3.Angle(heading, body.forward) > .1f)
            {
                turningFrames++;
                Require(Mathf.Min(left.position.y,right.position.y) < .115f, "No low ankle during turn");
            }
        }
        Require(faced && turningFrames > 2, "Incomplete turn");
        for (int i = 0; i < hz; i++) Step(Vector3.zero);
        Require(Mathf.Max(left.position.y, right.position.y) < .1f, "Unfinished closing step");
        var stopped = body.position;
        for (int i = 0; i < hz*3; i++) Step(Vector3.zero);
        Require(Vector3.Distance(body.position, stopped) < .002f, "Idle drift");
        for (int i = 0; i < hz; i++) Step(-f, true);
        var facing = body.forward;
        for (int i = 0; i < hz/2; i++) Step(f, true, i == 0);
        Require(body.position.y > stopped.y + .1f && Vector3.Angle(body.forward, facing) < .1f, "Air turn");
        Debug.Log($"ILYA {hz} Hz, pace {pace:F3}, elbow {min:F1}–{max:F1}, turn samples {turningFrames}");
        actor.gameObject.SetActive(false);
        UnityEngine.Object.Destroy(actor.gameObject);
    }
}
