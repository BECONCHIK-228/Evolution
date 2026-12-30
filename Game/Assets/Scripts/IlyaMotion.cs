using UnityEngine;

namespace Panos.City
{
    // Procedural pose for the shared KEM-0001 skeleton. All lengths are in metres.
    internal sealed class IlyaMotion
    {
        private readonly Transform actor, model;
        private readonly Joint hips, chest, head;
        private readonly Limb left, right;
        private float weight, run, air, compression, recovery, breath, lift;
        private Vector3 lean;
        private float lastHeight, stepOffset;
        private RaycastHit[] hits = new RaycastHit[8];

        private readonly struct Joint
        {
            public readonly Transform bone;
            private readonly Quaternion rest, axes;

            public Joint(Transform actor, Transform bone)
            {
                this.bone = bone;
                rest = bone.localRotation;
                axes = Quaternion.Inverse(bone.parent.rotation) * actor.rotation;
            }

            public void Pose(float x = 0, float y = 0, float z = 0)
                => Rotate(Quaternion.Euler(x, y, z));

            public void Rotate(Quaternion offset)
                => bone.localRotation = axes * offset * Quaternion.Inverse(axes) * rest;
        }

        // Semi-implicit angular spring. The controller supplies substeps <= 1/60 s.
        private struct Spring
        {
            private float angle, velocity;
            private bool initialized;

            public float Follow(float goal, float frequency, float lower, float upper, float dt)
            {
                if (!initialized)
                {
                    angle = Mathf.Clamp(goal, lower, upper);
                    initialized = true;
                }
                float torque = frequency * frequency * (goal - angle) - 1.65f * frequency * velocity;
                velocity += torque * dt;
                angle += velocity * dt;
                if (angle < lower || angle > upper)
                {
                    velocity = 0;
                    angle = Mathf.Clamp(angle, lower, upper);
                }
                return angle;
            }
        }

        private sealed class Digit
        {
            private readonly Joint baseJoint, middle, tip;
            private readonly Vector3 axis, spreadAxis;
            private readonly int index;
            private Spring bend, curl, distal, spread;

            public Digit(Joint proximal, Joint intermediate, Joint end, int index, Transform actor,
                Vector3 palmNormal, Vector3 opposition)
            {
                this.index = index;
                baseJoint = proximal;
                middle = intermediate;
                tip = end;
                var along = actor.InverseTransformDirection(end.bone.position - proximal.bone.position).normalized;
                // The thumb opposes the palm, the other four digits close into it.
                var toward = index == 0 ? (opposition + palmNormal * .3f) : palmNormal;
                axis = Vector3.Cross(along, toward).normalized;
                spreadAxis = Vector3.Cross(axis, along).normalized;
            }

            public void Step(float grip, float inertia, float opening, float dt)
            {
                float stiffness = 24 - index * 1.35f;
                bool thumb = index == 0;
                float baseRest = thumb ? 7 : 6 + 2.5f * index;
                float middleRest = thumb ? 9 : 11 + 3 * index;
                float flex = bend.Follow(baseRest + grip * (thumb ? 12 : 22) + inertia - opening * 6,
                    stiffness, 0, thumb ? 27 : 52, dt);
                float mid = curl.Follow(middleRest + grip * (thumb ? 14 : 32) + 1.25f * inertia - opening * 9,
                    stiffness + 3, 0, thumb ? 31 : 68, dt);
                float coupling = thumb ? .64f : index == 4 ? .57f : index == 1 ? .77f : .75f;
                float end = distal.Follow(mid * coupling + inertia * .3f, stiffness + 5, 0, thumb ? 23 : 47, dt);
                float fan = spread.Follow((thumb ? -5 : index - 2.5f) * (opening * 2 - grip * 1.5f),
                    stiffness - 3, -12, 12, dt);
                baseJoint.Rotate(Quaternion.AngleAxis(fan, spreadAxis) * Quaternion.AngleAxis(flex, axis));
                middle.Rotate(Quaternion.AngleAxis(mid, axis));
                tip.Rotate(Quaternion.AngleAxis(end, axis));
            }
        }

        private sealed class Limb
        {
            public Joint clavicle, arm, elbow, hand, thigh, shin;
            public Transform foot;
            public readonly Digit[] fingers = new Digit[5];
            public Spring shoulder, lateral, flexion, wristPitch, wristRoll;
            public float restFlex;
            public Vector3 hinge;
            public Quaternion sole;
            public float ground, slope, expression, targetExpression;
            public int sign;
            public Vector3 anchor, target;
            public Quaternion facing;
        }

        public IlyaMotion(Transform actor, Transform model)
        {
            this.actor = actor;
            lastHeight = actor.position.y;
            this.model = model;
            var bones = model.GetComponentsInChildren<Transform>(true);
            Transform Bone(string name) => System.Array.Find(bones, t => t.name == name)
                ?? throw new System.InvalidOperationException("Илья: отсутствует кость " + name);
            Joint Bind(string name) => new Joint(actor, Bone(name));
            Limb Side(string suffix)
            {
                // Lower the A-pose before binding swing axes in character space.
                var arm = Bone("upperarm01" + suffix);
                var wrist = Bone("wrist" + suffix);
                var v = actor.InverseTransformDirection(wrist.position - arm.position);
                float angle = Vector3.SignedAngle(new Vector3(v.x, v.y, 0),
                    new Vector3(Mathf.Sign(v.x) * .19f, -1, 0), Vector3.forward);
                arm.rotation = Quaternion.AngleAxis(angle, actor.forward) * arm.rotation;
                var foot = Bone("foot" + suffix);
                var limb = new Limb {
                    sign = suffix == ".L" ? -1 : 1,
                    clavicle = Bind("clavicle" + suffix),
                    arm = Bind("upperarm01" + suffix), elbow = Bind("lowerarm01" + suffix),
                    hand = Bind("wrist" + suffix), thigh = Bind("upperleg01" + suffix),
                    shin = Bind("lowerleg01" + suffix), foot = foot,
                    sole = Quaternion.Inverse(actor.rotation) * foot.rotation
                };
                var upper = limb.elbow.bone.position - arm.position;
                var lower = wrist.position - limb.elbow.bone.position;
                limb.restFlex = Vector3.Angle(upper, lower);
                limb.hinge = actor.InverseTransformDirection(Vector3.Cross(upper, lower).normalized);

                Vector3 Knuckle(int i) => Bone($"finger{i}-1" + suffix).position;
                var normal = Vector3.Cross(Knuckle(2) - Knuckle(5), Knuckle(3) - wrist.position);
                var palm = -limb.sign * actor.InverseTransformDirection(normal.normalized);
                var opposition = actor.InverseTransformDirection((Knuckle(4) - Knuckle(1)).normalized);
                for (int i = 0; i < limb.fingers.Length; i++)
                {
                    Joint Segment(int j) => Bind($"finger{i + 1}-{j}" + suffix);
                    limb.fingers[i] = new Digit(Segment(1), Segment(2), Segment(3), i, actor, palm, opposition);
                }
                return limb;
            }
            hips = Bind("root");
            chest = Bind("spine03");
            lumbar = Bind("spine05");
            lowerChest = Bind("spine04");
            upperChest = Bind("spine02");
            shoulders = Bind("spine01");
            neckBase = Bind("neck01");
            neckMid = Bind("neck02");
            neckTop = Bind("neck03");
            head = Bind("head");
            headRest = Quaternion.Inverse(actor.rotation) * head.bone.rotation;
            left = Side(".L");
            right = Side(".R");
        }

        private static float Blend(float rate, float dt) => 1 - Mathf.Exp(-rate * dt);

        // A step starts at contact, not at a particular frame of a looping clip.
        private Limb support, free;
        private float phase, variation, turnIntent, load, loadRate, armDrive, armRate;
        private float reach, stepTime, turnAmount, handBias, rhythm, strideSpeed;
        private Vector3 landingPoint;
        private bool planLanding, slowing;
        private int sequence;
        private bool moving, pivot, resting = true;
        private Quaternion initialFacing;

        private static float Ease(float from, float to, float t)
            => Mathf.SmoothStep(0, 1, Mathf.InverseLerp(from, to, t));

        private void Plant(Limb leg, Vector3 position)
        {
            leg.anchor = position;
            leg.facing = actor.rotation;
        }

        private void BeginStep(float speed, float angle, bool turning)
        {
            // Different, reproducible impulses per contact. No frame noise or Unity random state.
            sequence++;
            variation = .65f * Mathf.Sin(sequence * 2.17f) + .35f * Mathf.Sin(sequence * .77f);
            rhythm = .6f * Mathf.Sin(sequence * 1.39f) + .4f * Mathf.Sin(sequence * .53f);
            free.targetExpression = .7f * Mathf.Sin(sequence * 1.81f) + .3f * variation;
            pivot = turning;
            initialFacing = actor.rotation;
            turnAmount = turning ? Mathf.Clamp(angle, -48, 48) : 0;
            float pace = Mathf.InverseLerp(1.9f, 4.7f, speed);
            float maneuver = Mathf.InverseLerp(8, 70, Mathf.Abs(angle));
            stepTime = turning ? .235f : Mathf.Lerp(.485f, .294f, pace) * (1 - .39f * maneuver);
            // Starting from parallel feet leaves only half a stride before toe-off.
            float launch = turning ? 0 : 1 - Mathf.InverseLerp(.15f, 1.15f, speed);
            stepTime *= (1 + .044f * rhythm) * (1 - .27f * launch);
            // A short first placement leaves less room for the second step.
            // Transfer weight before the stance knee hits its extension limit.
            if (!turning && !slowing && speed > 1 && speed < 1.9f)
            {
                float ahead = Vector3.Dot(support.anchor - actor.position, actor.forward);
                stepTime = Mathf.Min(stepTime, Mathf.Clamp((ahead + .405f) / 1.42f, .29f, .52f));
            }
            reach = turning ? 0 : Mathf.Lerp(.322f, .445f, pace) * (1 + .056f * variation) * (1 - .53f * maneuver) * (1 - .18f * launch);
            phase = 0;
            planLanding = true;
            moving = true;
        }

        // Linear inverted pendulum in the sagittal plane. Speed is lowest above the foot.
        // Subtract the mean squared excursion L²/12 to keep the requested pace over a step.
        public float WalkSpeed(float pace)
        {
            if (resting || pivot || support == null || pace > 2 || air > .1f) return pace;
            float half = .5f * pace * stepTime;
            float x = Mathf.Clamp(Vector3.Dot(actor.position - support.anchor, actor.forward), -half, half);
            float energy = 9.81f / .91f * (x * x - half * half / 3);
            float v = Mathf.Sqrt(Mathf.Max(0, pace * pace + energy));
            // Knee compliance and the second foot soften the exchange of support.
            return Mathf.Lerp(pace, v, .53f * weight * (1 - run));
        }

        public float BrakeRate(float speed)
        {
            float loading = moving ? 1 - Ease(.08f, .52f, phase) : .5f;
            return Mathf.Lerp(4.4f, 14f, Mathf.InverseLerp(1.65f, 5.6f, speed)) * (.88f + .3f * loading);
        }

        private Spring hipHinge, shoulderDrop, pelvisFore, pelvisHeight, trunkPitch, trunkRoll, trunkTwist, lookYaw, lookPitch, lookRoll;
        private float idleTime, idle, sway, glance, exertion, pivotWeight, braking, settle;
        private float lastSpeed, pressure, shoulderLoad;
        private readonly Joint lumbar, lowerChest, upperChest, shoulders, neckBase, neckMid, neckTop;
        private readonly Quaternion headRest;

        private void PoseBody(float dt, float speed, float angle, float wave, float impulse, float effort,
            float crouch, bool grounded)
        {
            bool still = grounded && speed < .04f && !moving && Mathf.Abs(angle) < 1;
            idleTime = still ? idleTime + dt : 0;
            idle = Mathf.Lerp(idle, Ease(.18f, 1.1f, idleTime), Blend(6, dt));
            exertion = Mathf.Lerp(exertion, run, Blend(run > exertion ? 2 : .38f, dt));
            breath += dt * (1.42f + 1.58f * exertion + .09f * Mathf.Sin(breath * .43f));
            float inhale = Mathf.Sin(breath) + .13f * Mathf.Sin(2 * breath);
            float rest = idle * (1 - exertion * .45f);
            sway = rest * Mathf.Sin(.68f * idleTime + .42f * Mathf.Sin(1.37f * idleTime));
            float pause = Mathf.Repeat(idleTime, 11.6f);
            float glanceGoal = 13 * (Ease(2.1f, 2.7f, pause) - Ease(3.42f, 4.3f, pause))
                - 17 * (Ease(7.23f, 7.89f, pause) - Ease(8.9f, 9.95f, pause));
            glance = Mathf.Lerp(glance, rest * glanceGoal, Blend(7, dt));
            float decel = dt > 0 ? Mathf.Clamp01((lastSpeed - speed) / (dt * 10)) : 0;
            lastSpeed = speed;
            braking = Mathf.Lerp(braking, grounded ? decel : 0, Blend(12, dt));
            settle = Mathf.Lerp(settle, braking, Blend(5, dt));

            // The landing leg takes load before the sternum; the shoulder follows last.
            // Use the actual stance ankle, including the height difference on a stair.
            float ankleAhead = Vector3.Dot(support.anchor - actor.position, actor.forward);
            float contact = Ease(-.14f, .22f, ankleAhead);
            float terrain = Mathf.Clamp(support.ground - free.ground, -.18f, .18f);
            // The shirt and shoulder line lag behind the hips. Start preparing the
            // trunk before the next heel strike, so peak flexion occurs at loading.
            float walking = (1 - run) * (1 - pivotWeight);
            float anticipation = .5f + .5f * Mathf.Cos((phase - .025f) * 2 * Mathf.PI);
            float drive = Mathf.Lerp(impulse, anticipation * (.45f + .55f * anticipation), walking);
            float force = effort * drive * (1 + .075f * variation + terrain) * (.91f + .09f * contact);
            pressure = hipHinge.Follow(force, 30, 0, 1.3f, dt);
            float transfer = support.sign * Mathf.Sin(Mathf.PI * (phase + .16f)) * effort;
            shoulderLoad = shoulderDrop.Follow(Mathf.Lerp(support.sign * pressure, transfer, walking),
                26, -1.2f, 1.2f, dt);
            float shift = .042f * load + .03f * sway + .009f * shoulderLoad;
            float height = pelvisHeight.Follow(-.021f - crouch - .014f * braking + .003f * inhale
                - .004f * Mathf.Abs(sway), 27, -.29f, .01f, dt);
            float fore = pelvisFore.Follow(-.037f * braking + .012f * settle - .013f * pressure,
                22, -.05f, .02f, dt);
            model.localPosition = new Vector3(shift, stepOffset + height, fore);
            float bend = 5.4f * weight + 7.6f * run + 7 * lean.z + 60 * compression + 9 * air
                + (10 - 4 * run) * pressure + 6 * settle - 4 * braking + 2 * exertion - .8f * inhale;
            float pitch = trunkPitch.Follow(bend, 30, -10, 32, dt);
            float roll = trunkRoll.Follow(-8 * lean.x - 2.4f * load - 4 * shoulderLoad - 2 * sway, 24, -14, 14, dt);
            float counterSwing = Mathf.Lerp(6 * armDrive, 7.2f * wave + 1.4f * armDrive, walking);
            float twist = trunkTwist.Follow(-counterSwing + 16 * turnIntent + .23f * glance, 24, -27, 27, dt);
            float pelvicYaw = 5 * wave + 1.8f * sway;
            float pelvicRoll = 3.1f * load + 2.4f * sway - 3 * lean.x;
            float hinge = 2.9f * pressure;
            hips.Pose(.36f * pitch + hinge, pelvicYaw, pelvicRoll);
            float unwind = twist - pelvicYaw;
            float counterRoll = roll - pelvicRoll;
            lumbar.Pose(.16f * pitch, .19f * unwind, .35f * counterRoll);
            lowerChest.Pose(.17f * pitch, .24f * unwind, .29f * counterRoll);
            chest.Pose(.15f * pitch - .26f * hinge, .26f * unwind, .20f * counterRoll);
            upperChest.Pose(.12f * pitch - .38f * hinge, .19f * unwind, .10f * counterRoll);
            shoulders.Pose(.04f * pitch - .36f * hinge - .45f * inhale, .12f * unwind, .06f * counterRoll);

            // Stabilize gaze in actor space, distributing the residual over the cervical chain.
            float yawGoal = Mathf.Clamp(angle * .72f, -49, 49) + glance + 1.1f * armDrive;
            float yaw = lookYaw.Follow(yawGoal, 21, -54, 54, dt);
            float nod = lookPitch.Follow(2.3f * weight + 3 * run + 2.5f * pressure + 2 * lean.z + 21 * compression
                + 5 * air * (1 - lift) + 1.2f * inhale * idle - crouch * 16 + 3 * settle, 18, -9, 15, dt);
            float tilt = lookRoll.Follow(.18f * roll - 2 * turnIntent + .8f * sway, 16, -6, 6, dt);
            neckBase.Pose();
            neckMid.Pose();
            neckTop.Pose();
            head.Pose();
            var target = actor.rotation * Quaternion.Euler(nod, yaw, tilt) * headRest;
            var correction = target * Quaternion.Inverse(head.bone.rotation);
            void Share(Joint joint, float fraction)
            {
                joint.bone.rotation = Quaternion.Slerp(Quaternion.identity, correction, fraction) * joint.bone.rotation;
            }
            Share(neckBase, .27f);
            Share(neckMid, .28f);
            Share(neckTop, .22f);
            Share(head, .23f);
        }

        // Called only after a successful capsule sweep. Never rotate in flight.
        public void Animate(Vector3 travel, Vector3 acceleration, bool grounded, float vertical, float impact,
            float dt, Vector3 desired = default, bool turning = false)
        {
            float speed = dt > 0 ? travel.magnitude / dt : 0;
            float angle = desired.sqrMagnitude > .01f ? Vector3.SignedAngle(actor.forward, desired, Vector3.up) : 0;
            turnIntent = Mathf.Lerp(turnIntent, Mathf.Clamp(angle / 80, -1, 1), Blend(11, dt));
            if (support == null || (grounded && (impact > 2 || (actor.position - support.anchor).sqrMagnitude > 4)))
            {
                support = left;
                free = right;
                Plant(left, actor.TransformPoint(-.14f, 0, 0));
                Plant(right, actor.TransformPoint(.14f, 0, 0));
                left.target = left.anchor;
                right.target = right.anchor;
                phase = 0;
                moving = pivot = false;
                resting = true;
            }
            // Excess travel in the two test modes must not restart the gait every few metres.
            if (speed > 5.61f)
            {
                var excess = travel * (1 - 5.6f / speed);
                left.anchor += excess;
                right.anchor += excess;
            }
            bool wantsPivot = turning && Mathf.Abs(angle) > .15f && speed < .18f;
            bool walking = speed > .08f;
            slowing = turning || desired.sqrMagnitude < .01f;
            // A stop can fall exactly between two contacts. Finish the trailing step
            // even when there is no unfinished swing to trigger the closing step.
            if (grounded && !moving && !walking && !wantsPivot && !resting)
            {
                resting = true;
                BeginStep(0, 0, false);
            }
            if (grounded && !moving && (walking || wantsPivot))
            {
                if (wantsPivot && resting && angle * free.sign < 0) (support, free) = (free, support);
                BeginStep(speed, angle, wantsPivot);
                resting = false;
            }
            if (grounded && moving)
            {
                float duration = pivot ? stepTime : Mathf.Min(stepTime,
                    Mathf.Lerp(.52f, .31f, Mathf.InverseLerp(1.9f, 4.7f, speed)));
                if (slowing && !pivot) duration = Mathf.Lerp(.23f, duration, Ease(.08f, 1.32f, speed));
                float nextPhase = phase + dt / duration;
                // Do not park the pose at the end of the step for a fraction of a
                // frame. Resolve contact at its actual time, then spend the remaining
                // time on the new support. Keep the explicit closing and pivot steps.
                if (nextPhase > 1 && walking && !slowing && !pivot && !resting && !planLanding)
                {
                    float remaining = (nextPhase - 1) * duration;
                    Vector3 strike = actor.position - travel * (remaining / dt)
                        + actor.forward * (.25f + .012f * variation) + actor.right * (free.sign * .09f);
                    Plant(free, Vector3.Lerp(landingPoint, strike, run));
                    (support, free) = (free, support);
                    BeginStep(speed, angle, false);
                    nextPhase = remaining / stepTime;
                }
                phase = Mathf.Min(1, nextPhase);
                if (pivot)
                {
                    float rotation = turnAmount * Ease(.15f, .94f, phase);
                    actor.rotation = initialFacing * Quaternion.Euler(0, rotation, 0);
                }
                else if (!turning && Mathf.Abs(angle) > .1f && phase < Mathf.Lerp(1, .56f, run))
                    actor.rotation = Quaternion.RotateTowards(actor.rotation, Quaternion.LookRotation(desired), dt * 220);
            }

            strideSpeed = Mathf.Lerp(strideSpeed, Mathf.Min(speed, 5.6f), Blend(14, dt));
            weight = Mathf.Lerp(weight, walking ? Mathf.Clamp01(speed / 1.35f) : 0, Blend(13, dt));
            run = Mathf.Lerp(run, Mathf.InverseLerp(1.9f, 4.7f, speed), Blend(11, dt));
            air = Mathf.Lerp(air, grounded ? 0 : 1, Blend(19, dt));
            lift = Mathf.Lerp(lift, Mathf.InverseLerp(-3, 4, vertical), Blend(20, dt));
            lean = Vector3.Lerp(lean, Vector3.ClampMagnitude(actor.InverseTransformDirection(acceleration) / 14, 1), Blend(10, dt));
            if (impact > 2) recovery += Mathf.Min(5, impact * .65f);
            if (dt > 0) compression = Mathf.SmoothDamp(compression, 0, ref recovery, .14f, 10, dt);
            pivotWeight = Mathf.Lerp(pivotWeight, pivot ? .6f : 0, Blend(17, dt));

            // Weight moves over the planted shoe. The opposite shoulder follows the pelvis with a lag.
            float effort = (1 - air) * Mathf.Max(pivotWeight, weight);
            float wave = -support.sign * Mathf.Cos(phase * Mathf.PI) * effort;
            float transfer = Mathf.Sin(phase * Mathf.PI);
            float impulse = Mathf.Sin(Mathf.PI * Mathf.Clamp01(phase / .56f));
            impulse *= impulse;
            if (dt > 0)
            {
                load = Mathf.SmoothDamp(load, support.sign * transfer * effort * (1 + variation * .09f),
                    ref loadRate, .065f, 20, dt);
                armDrive = Mathf.SmoothDamp(armDrive, wave * (1 + .1f * rhythm), ref armRate, .087f, 40, dt);
            }
            handBias = Mathf.Lerp(handBias, lean.z + .45f * turnIntent, Blend(7, dt));
            // The stance hip rises as it passes over the planted shoe. Knee flexion
            // absorbs weight just after contact, then the trailing ankle releases.
            float supportX = Mathf.Clamp(Vector3.Dot(actor.position - support.anchor, actor.forward), -.35f, .35f);
            float drop = .91f - Mathf.Sqrt(.91f * .91f - supportX * supportX);
            drop = Mathf.Lerp(drop, .058f, Ease(.77f, 1, phase));
            // Round off the height curve across the exchange of support. A second
            // abrupt dip as the knee loads makes the leg buckle after heel strike.
            float exchange = .5f + .5f * Mathf.Cos(2 * Mathf.PI * (phase + .065f));
            float walkDrop = .014f + .039f * exchange + .24f * drop + .009f * impulse;
            float crouch = compression + effort * Mathf.Lerp(walkDrop,
                .025f + .092f * impulse, run) + Mathf.Abs(lean.z) * .022f;
            float rise = actor.position.y - lastHeight;
            lastHeight = actor.position.y;
            if (grounded && impact < 2) stepOffset = Mathf.Clamp(stepOffset - rise, -.21f, .21f);
            stepOffset = Mathf.Lerp(stepOffset, 0, Blend(18, dt));
            PoseBody(dt, speed, angle, wave, impulse, effort, crouch, grounded);

            PoseSide(support, true, dt);
            PoseSide(free, false, dt);
            if (moving && phase >= 1)
            {
                Plant(free, free.target);
                (support, free) = (free, support);
                // One closing step brings the trailing foot under the hips.
                bool close = !walking && !wantsPivot && !resting;
                resting = !walking && !wantsPivot;
                pivot = false;
                moving = false;
                phase = 0;
                if (close) BeginStep(0, 0, false);
            }
        }

        private static float Segment(float time, float start, float end, float a, float b, float va, float vb)
        {
            float t = (time - start) / (end - start);
            return Mathf.Lerp(a, b, t * t * (3 - 2 * t))
                + (end - start) * t * (1 - t) * (va * (1 - t) - vb * t);
        }

        private void PoseSide(Limb side, bool planted, float dt)
        {
            int sign = side.sign;
            float t = planted ? 0 : phase;
            // Ease the change in velocity near toe-off and heel strike.
            float swing = t * t * (3 - 2 * t + .48f * (1 - t) * (1 - t));
            swing -= t * t * (1 - t) * (1 - t) * (1 - 2 * t) * .83f;
            float arc = Mathf.Sin(Mathf.PI * swing);
            float lead = reach * Ease(.03f, 1.26f, strideSpeed);
            if (slowing) lead *= Ease(.06f, 1.32f, lastSpeed);
            var target = side.anchor;
            if (!planted && moving)
            {
                // A moving endpoint tied to instantaneous speed used to jerk the ankle back
                // and forth. Track the predicted world contact, settling before heel strike.
                float advance = strideSpeed * stepTime * (1 - t);
                if (slowing) advance = Mathf.Min(advance, lastSpeed * lastSpeed / (2 * BrakeRate(lastSpeed)));
                var estimate = actor.TransformPoint(sign * Mathf.Lerp(.139f, .09f, weight), 0, lead + advance);
                if (planLanding || pivot) landingPoint = estimate;
                else
                {
                    float rate = slowing ? 22 : Mathf.Lerp(17, 0, Ease(.54f, .94f, t));
                    landingPoint = Vector3.Lerp(landingPoint, estimate, Blend(rate, dt));
                }
                planLanding = false;
                target = Vector3.Lerp(side.anchor, landingPoint, swing);
            }
            // Rolled contact spans the step boundary. The ankle continues over the
            // forefoot while weight passes to the other leg, then the toe clears.
            float u = planted ? phase : 1 + phase;
            float push = Ease(.44f, 1.14f, u) * (1 - Ease(1.14f, 1.66f, u));
            float heelStrike = planted ? 1 - Ease(0, .34f, phase) : Ease(.61f, .97f, phase);
            float walkToe = weight * (28 * push - 10 * heelStrike);
            float runPush = Ease(.24f, .87f, u) * (1 - Ease(1.04f, 1.66f, u));
            float toe = Mathf.Lerp(walkToe, 52 * runPush - 5 * heelStrike, run);
            float walkLift = arc * (.061f + .006f * variation) + weight * push * .074f;
            float runLift = .34f * Ease(.26f, .99f, u) * (1 - Ease(.99f, 2, u));
            float y = Mathf.Lerp(walkLift, runLift, run) + .0007f * Mathf.Max(0, -toe);

            // At test velocities visual stride is capped; never stretch the skeleton to chase the capsule.
            Vector3 local = actor.InverseTransformPoint(target);
            // Ease into the leg's reach limit instead of abruptly cutting ankle velocity.
            if (local.z < -.41f)
                local.z = -.52f + .11f * Mathf.Exp((local.z + .41f) / .11f);
            else if (local.z > .41f)
                local.z = .51f - .1f * Mathf.Exp((.41f - local.z) / .1f);
            // The sprint swing starts during the flight between contacts.
            // Match both position and hip-relative velocity at each junction.
            if (run > .001f && !pivot && u > .29f)
            {
                float rate = Mathf.Min(strideSpeed * stepTime, 1.72f);
                float strike = .25f + .012f * variation;
                float z;
                if (u < .65f)
                    z = Segment(u, .29f, .65f, strike - rate * .29f, -.51f, -rate, 0);
                else if (u < 1.78f)
                    z = Segment(u, .65f, 1.78f, -.51f, .414f, 0, 0);
                else
                    z = Segment(u, 1.78f, 2, .414f, strike, 0, -rate);
                local.z = Mathf.Lerp(local.z, z, run);
            }
            local.x = Mathf.Clamp(local.x, -.34f, .34f);
            local.y = 0;
            side.target = actor.TransformPoint(local);
            // Keep the nominal plant point separate from the ankle. Pivot about
            // the shoe's forefoot or heel rather than pitching about a fixed ankle.
            float pitch = walkToe * Mathf.Deg2Rad;
            float pivotZ = pitch >= 0 ? .17f : -.06f;
            float forward = pivotZ * (1 - Mathf.Cos(pitch)) + .077f * Mathf.Sin(pitch);
            var rolled = side.target + (side.facing * Vector3.forward) * (forward * (1 - run));
            target = Vector3.Lerp(rolled, actor.TransformPoint(sign * .105f, 0, -.12f + sign * .21f * lift), air);
            target.y += .076f;
            Probe(side, target, dt);
            target.y += Mathf.Lerp(y + side.ground, .085f + lift * (.17f + .05f * sign), air);
            var facing = Quaternion.Slerp(side.facing, actor.rotation, Mathf.Max(swing, air));
            SolveLeg(side, sign, target, toe + air * (13 - sign * 18 * lift) + side.slope * (1 - air), facing);

            PoseArm(side, sign, dt);
        }

        private void PoseArm(Limb side, int sign, float dt)
        {
            // Keep the walk loose. Sprint flexion, airborne balance and landing are separate drives.
            side.expression = Mathf.Lerp(side.expression, side.targetExpression, Blend(9, dt));
            float arm = -sign * armDrive * (1 + .11f * side.expression);
            float balance = 4 * handBias + sign * 8 * turnIntent + 2 * sway
                + 6 * settle - 10 * braking + idle * Mathf.Sin(breath + sign);
            float landing = Mathf.Clamp01(compression * 9);
            float swingAngle = 4 + 13 * run + arm * (15 + 29 * run) + balance;
            float jumpAngle = sign * 44 * lift - 14;
            float shoulder = side.shoulder.Follow(Mathf.Lerp(swingAngle, jumpAngle, air) + 13 * landing,
                28, -63, 74, dt);
            float lateral = side.lateral.Follow(2 + air * 26 + landing * 9 + Mathf.Abs(turnIntent) * 9
                + 2.5f * Mathf.Abs(load), 23, 1, 39, dt);
            side.clavicle.Pose(0, -sign * 2.6f * arm, -3.2f * shoulderLoad + sign * .85f * Mathf.Sin(breath));
            side.arm.Pose(shoulder - 5 * pressure, 0, sign * lateral);

            float walkFlex = 12 + sign * 2 * sway - 5 * arm + 2 * side.expression * weight + 3 * Mathf.Abs(handBias);
            float runFlex = 79 - 13 * arm + 4 * side.expression;
            float elbowGoal = Mathf.Lerp(walkFlex, runFlex, run) + 9 * Mathf.Abs(turnIntent);
            elbowGoal = Mathf.Lerp(elbowGoal, 34 + 18 * lift - sign * 8 * lift, air) + 10 * landing;
            float flex = side.flexion.Follow(elbowGoal, 24, 5, 105, dt);
            side.elbow.Rotate(Quaternion.AngleAxis(flex - side.restFlex, side.hinge));

            float inertia = Mathf.Clamp(-sign * armRate * .42f + lean.z * 3 - landing * 4, -7, 7);
            float wristPitch = side.wristPitch.Follow(inertia + 3 * arm - air * 5, 19, -15, 15, dt);
            float wristRoll = side.wristRoll.Follow(-sign * (4 + 3 * handBias + 4 * run) + 2 * load, 16, -14, 14, dt);
            side.hand.Pose(wristPitch, 0, wristRoll);
            float grip = Mathf.Clamp01(.08f + run * .78f + .085f * side.expression * weight
                + .06f * Mathf.Abs(lean.z) - .55f * air);
            float opening = Mathf.Clamp01(.72f * air + .6f * landing + .23f * Mathf.Abs(turnIntent));
            foreach (var digit in side.fingers)
                digit.Step(grip, inertia * .55f + wristPitch * .17f + .55f * Mathf.Sin(breath + sign), opening, dt);
        }

        private void Probe(Limb side, Vector3 target, float dt)
        {
            var origin = target + Vector3.up * .32f;
            int n;
            while ((n = Physics.RaycastNonAlloc(origin, Vector3.down, hits, .8f,
                Physics.DefaultRaycastLayers, QueryTriggerInteraction.Ignore)) == hits.Length)
                System.Array.Resize(ref hits, hits.Length * 2);
            float nearest = .8f, height = 0, pitch = 0;
            for (int i = 0; i < n; i++)
            {
                var hit = hits[i];
                if (hit.distance >= nearest || hit.normal.y < .707f || hit.transform.IsChildOf(actor)) continue;
                nearest = hit.distance;
                height = Mathf.Clamp(hit.point.y - actor.position.y, -.28f, .3f);
                pitch = Mathf.Atan2(Vector3.Dot(hit.normal, actor.forward), hit.normal.y) * Mathf.Rad2Deg;
            }
            side.ground = Mathf.Lerp(side.ground, height, Blend(26, dt));
            side.slope = Mathf.Lerp(side.slope, pitch, Blend(18, dt));
        }

        private void SolveLeg(Limb side, int sign, Vector3 target, float pitch, Quaternion facing)
        {
            side.thigh.Pose();
            side.shin.Pose();
            var hip = side.thigh.bone;
            var knee = side.shin.bone;
            Vector3 axis = target - hip.position;
            float upper = Vector3.Distance(knee.position, hip.position);
            float lower = Vector3.Distance(knee.position, side.foot.position);
            // The analytic knee angle has an infinite derivative at full extension.
            // Ease into the final two centimetres instead of snapping to a straight leg.
            float limit = upper + lower - .001f;
            float distance = Mathf.Max(axis.magnitude, Mathf.Abs(upper - lower) + .001f);
            float clearance = target.y - actor.position.y - side.ground - .076f;
            float softness = Mathf.Lerp(.012f, .023f, weight) + .032f * run * Ease(0, .13f, clearance);
            if (distance > limit - softness)
                distance = limit - softness * Mathf.Exp((limit - softness - distance) / softness);
            axis.Normalize();
            Vector3 pole = Vector3.ProjectOnPlane(actor.forward + sign * .09f * actor.right, axis).normalized;
            float along = (upper * upper - lower * lower + distance * distance) / (2 * distance);
            var bend = axis * along + pole * Mathf.Sqrt(Mathf.Max(0, upper * upper - along * along));
            hip.rotation = Quaternion.FromToRotation(knee.position - hip.position, bend) * hip.rotation;
            knee.rotation = Quaternion.FromToRotation(side.foot.position - knee.position, axis * distance - bend) * knee.rotation;
            side.foot.rotation = facing * Quaternion.Euler(pitch, 0, 0) * side.sole;
        }
    }
}
