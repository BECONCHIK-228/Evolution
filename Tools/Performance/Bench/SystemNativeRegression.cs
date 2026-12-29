using System;using UnityEditor;using UnityEngine;using UnityEditor.SceneManagement;using Panos.CityEditor;
public static class SystemNativeRegression {
 public static void Run(){if(!Application.isBatchMode)throw new InvalidOperationException("Run in isolated batch mode only.");
 int f=0;void Check(string name,Action a){try{a();Debug.Log("SYSTEM_REGRESSION_PASS "+name);}catch(Exception e){f++;Debug.LogWarning("SYSTEM_REGRESSION_FAIL "+name+": "+e);}}
 Check("924 map chunks and 6 original destinations",CityProject.Verify);Check("tram network mechanics",CityEditorWindow.VerifyTram);
 Check("tools, placement, streaming, street revision and Undo",CityEditorWindow.VerifyTools);
 Check("editing",CityProject.VerifyEditing);Check("road and lanes at Raduga",CityProject.VerifyRaduga);
 Debug.Log("SYSTEM_REGRESSION_END failures="+f);if(f>0)throw new InvalidOperationException("Regression failures="+f);}
}
