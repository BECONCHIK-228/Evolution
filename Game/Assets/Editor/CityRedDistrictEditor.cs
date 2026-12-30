using UnityEditor;
using UnityEngine;
using Panos.City;
namespace Panos.CityEditor {
 public static class CityRedDistrictEditor {
  [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров и Серебряный Бор — красный квартал")]
  public static void Focus(){
   var world=Object.FindFirstObjectByType<CityWorld>();
   if(!world){Debug.LogWarning("Откройте сцену Кемерова.");return;}
   var p=new Vector3(1265,8,1980);world.ShowArea(p,1);var v=SceneView.lastActiveSceneView;
   if(v){v.LookAt(p,Quaternion.Euler(25,265,0),185,false);v.Repaint();}
  }
 }
}
