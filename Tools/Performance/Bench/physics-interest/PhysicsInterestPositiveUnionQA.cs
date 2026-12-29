using UnityEngine;
using UnityEditor;
using UnityEditor.SceneManagement;
using System;
using System.Collections.Generic;
using System.Linq;
using System.IO;
using System.Reflection;
using System.Globalization;
using Panos.City;
using U=UnityEngine.Object;using D=UnityEngine.Debug;
[InitializeOnLoad]public static class PhysicsInterestPositiveUnionQA{
 const string Key="Evolution.PositiveUnionQA";static bool active;static CityWorld w;static Camera c;static StreamWriter output,rays;static int fake;
 static readonly MethodInfo reg=typeof(CityWorld).GetMethod("RegisterPhysicsInterest",new[]{typeof(Vector3),typeof(float),typeof(float),typeof(float),typeof(bool)}), prep=typeof(CityWorld).GetMethod("PreparePhysicsInterest",new[]{typeof(int),typeof(Vector3),typeof(float)}), unreg=typeof(CityWorld).GetMethod("UnregisterPhysicsInterest",new[]{typeof(int)}), refresh=typeof(CityWorld).GetMethod("RefreshPhysicsInterest",Type.EmptyTypes);
 static bool B=>reg!=null&&prep!=null&&unreg!=null&&refresh!=null;
 static readonly Dictionary<string,string[]> approved=new(){
  ["191090321408"]=new[]{"S68_Avenue","S68_BowTowers","S68_Courtyard","S68_EndWalls","S68_Lettering"},
  ["89918213120"]=new[]{"S68A_CourtyardWall","S68A_ExteriorGlazing_1","S68A_ExteriorGlazing_2","S68A_ExteriorGlazing_3","S68A_ExteriorGlazing_4","S68A_ExteriorGlazing_5","S68A_ExteriorWall","S68A_FlatGlazing_1","S68A_FlatGlazing_2","S68A_FlatGlazing_3","S68A_FlatGlazing_4","S68A_FlatGlazing_5","S68A_Lettering","S68A_Stairwell_1","S68A_Stairwell_2","S68A_Stairwell_3","S68A_Stairwell_4","S68A_Stairwell_5"},
  ["89918229504"]=new[]{"S97_Avenue","S97_Lettering","S97_Shell"},
  ["89918258176"]=new[]{"S95_Avenue","S95_Courtyard","S95_Lettering","S95_Shell"}};
 class Row {public string house,name;public MeshCollider collider;public Bounds box;}
 class Group {public string id;public Vector3 center;public Row[] rows;}
 static Group[] groups;static Row[] all;
 static PhysicsInterestPositiveUnionQA(){EditorApplication.playModeStateChanged+=s=>{if(s==PlayModeStateChange.EnteredPlayMode&&SessionState.GetBool(Key,false)){EditorApplication.update-=Step;EditorApplication.update+=Step;}};if(SessionState.GetBool(Key,false))EditorApplication.update+=Step;}
 static void Check(bool v,string m){if(!v)throw new InvalidOperationException(m);}
 public static void Run(){Check(Application.isBatchMode,"scratch batch only");EditorSceneManager.OpenScene("Assets/Scenes/Kemerovo.unity");Camera.main.transform.position=new Vector3(826,2,1592);SessionState.SetBool(Key,true);EditorApplication.update-=Step;EditorApplication.update+=Step;EditorApplication.EnterPlaymode();}
 static string Arg(){var x=Environment.GetCommandLineArgs();return x[Array.IndexOf(x,"-positiveOut")+1];}
 static int Add(Vector3 p)=>B?(int)reg.Invoke(w,new object[]{p,128f,0f,0f,false}):++fake;
 static bool Move(int h,Vector3 p)=>B?(bool)prep.Invoke(w,new object[]{h,p,0f}):w.LoadedChunk(w.CellAt(p))!=null;
 static void Drop(int h){if(B)unreg.Invoke(w,new object[]{h});}
 static void Refresh(){if(B)refresh.Invoke(w,null);Physics.SyncTransforms();}
 static double D2(Bounds b,Vector3 p){double x=Math.Max(0,Math.Max(b.min.x-p.x,p.x-b.max.x)),z=Math.Max(0,Math.Max(b.min.z-p.z,p.z-b.max.z));return x*x+z*z;}
 static int Need(Vector3 p)=>all.Count(q=>D2(q.box,p)<=128*128);
 static int NeedOnly(Vector3 p,Vector3 q)=>all.Count(r=>D2(r.box,p)<=128*128&&D2(r.box,q)>280*280);
 static string F(float v)=>v.ToString("F4",CultureInfo.InvariantCulture);
 static void Stage(string label,params Vector3[] source){var p=all.Count(q=>q.collider.enabled);var required=all.Count(q=>source.Any(s=>D2(q.box,s)<=128*128));var outside=all.Count(q=>source.Length>0&&source.All(s=>D2(q.box,s)>280*280));var disabled=all.Count(q=>!q.collider.enabled);if(B){foreach(var q in all){if(source.Any(s=>D2(q.box,s)<=128*128))Check(q.collider.enabled,"near registry collider disabled "+label+" "+q.house+"/"+q.name);if(source.Length>0&&source.All(s=>D2(q.box,s)>280*280))Check(!q.collider.enabled,"far disabled policy mismatch "+label+" "+q.house+"/"+q.name);}if(source.Length==0)Check(p==all.Length,"full fallback did not restore all");}output.WriteLine($"{label},{source.Length},{required},{outside},{p},{disabled},{w.LoadedCount}");output.Flush();}
 static void Colliders(){var g=new List<Group>();foreach(var item in approved){var h=w.LoadedChunks.SelectMany(x=>x.Houses).Single(k=>k.Id==item.Key);Check(h.Model,"missing house "+item.Key);var entries=h.Model.GetComponentsInChildren<MeshCollider>(true).Where(x=>item.Value.Contains(x.name)).OrderBy(x=>x.name,StringComparer.Ordinal).ToArray();Check(entries.Length==item.Value.Length,"approved house mismatch "+item.Key);Check(entries.All(x=>x.enabled&&x.gameObject.activeInHierarchy),"original collider disabled before policy");var bs=entries[0].bounds;foreach(var e in entries)bs.Encapsulate(e.bounds);var pos=bs.center;pos.y=2;g.Add(new Group{id=item.Key,center=pos,rows=entries.Select(x=>new Row{house=item.Key,name=x.name,collider=x,box=x.bounds}).ToArray()});}groups=g.OrderBy(x=>x.id,StringComparer.Ordinal).ToArray();all=groups.SelectMany(x=>x.rows).ToArray();Check(all.Length==30&&all.Select(x=>x.collider.GetInstanceID()).Distinct().Count()==30,"30 distinct admitted nodes");}
 static void Probe(Group g){foreach(var e in g.rows){Check(e.collider.enabled,"house collider should be enabled for probe "+e.name);var box=e.box;int idx=0;foreach(int axis in new[]{0,1})foreach(int sign in new[]{-1,1})foreach(float dy in new[]{.06f,.3f,.6f})foreach(float along in new[]{.2f,.5f,.8f}){var point=box.center;point.y=Mathf.Lerp(box.min.y,box.max.y,dy);Vector3 dir=axis==0?Vector3.right:Vector3.forward;if(axis==0){point.x=sign>0?box.min.x-3:box.max.x+3;point.z=Mathf.Lerp(box.min.z,box.max.z,along);}else{point.z=sign>0?box.min.z-3:box.max.z+3;point.x=Mathf.Lerp(box.min.x,box.max.x,along);}dir*=sign;var hit=e.collider.Raycast(new Ray(point,dir),out var h,box.size.magnitude+6);rays.WriteLine($"{g.id}/{e.name}/{idx++},{(hit?1:0)},{(hit?F(h.distance)+"|"+F(h.point.x)+":"+F(h.point.y)+":"+F(h.point.z)+"|"+F(h.normal.x)+":"+F(h.normal.y)+":"+F(h.normal.z):"")}");}}rays.Flush();}
 static void Step(){if(active||!SessionState.GetBool(Key,false)||!EditorApplication.isPlaying)return;active=true;try{System.Threading.Thread.CurrentThread.CurrentCulture=CultureInfo.InvariantCulture;var dst=Arg();Directory.CreateDirectory(dst);w=U.FindFirstObjectByType<CityWorld>();c=Camera.main;Check(w&&c,"missing map");var flight=c.GetComponent<CityFlight>();if(flight)flight.enabled=false;var walker=U.FindFirstObjectByType<CityThirdPerson>();if(walker)walker.enabled=false;var tram=U.FindFirstObjectByType<TramDriver>();if(tram)tram.enabled=false;
  if(Environment.GetCommandLineArgs().Contains("-expectPolicy"))Check(B,"candidate API missing");w.Clear();w.ShowArea(new Vector3(826,2,1592),2);Refresh();Colliders();output=new StreamWriter(Path.Combine(dst,"positive.csv"));output.WriteLine("stage,sources,required_min128,far_min280,enabled,disabled,loaded");rays=new StreamWriter(Path.Combine(dst,"facade-rays.csv"));rays.WriteLine("probe,hit,signature");
  File.WriteAllLines(Path.Combine(dst,"initial-locations.txt"),groups.Select(x=>$"{x.id},{x.center.x:F4},{x.center.z:F4},own={x.rows.Length},near={Need(x.center)}"));
  var options=new List<(Group houseGroup,Vector3 point)>();foreach(var g in groups){foreach(var q in g.rows.Select(r=>r.box.center).Append(g.center)){for(int a=0;a<8;a++){var p=q+Quaternion.Euler(0,a*45,0)*Vector3.forward*95;p.y=2;if(Need(p)>0)options.Add((g,p));}var center=q;center.y=2;if(Need(center)>0)options.Add((g,center));}}
  var pair=(from a in options from b in options where a.houseGroup!=b.houseGroup&&NeedOnly(a.point,b.point)>0&&NeedOnly(b.point,a.point)>0 orderby Math.Min(NeedOnly(a.point,b.point),NeedOnly(b.point,a.point)) descending,(a.point-b.point).sqrMagnitude descending select(a,b)).FirstOrDefault();Check(pair.a.houseGroup!=null&&pair.b.houseGroup!=null,"insufficient distinct source groups with 95m offsets");
  var A=new Group{id=pair.a.houseGroup.id,center=pair.a.point,rows=pair.a.houseGroup.rows};var B2=new Group{id=pair.b.houseGroup.id,center=pair.b.point,rows=pair.b.houseGroup.rows};var C=groups.First(q=>q.id!=A.id&&q.id!=B2.id);Check(Need(A.center)>0&&Need(B2.center)>0&&Need(C.center)>0&&NeedOnly(A.center,B2.center)>0&&NeedOnly(B2.center,A.center)>0,"insufficient distinct source groups");
  File.WriteAllLines(Path.Combine(dst,"locations.txt"),groups.Select(x=>$"{x.id},{x.center.x:F4},{x.center.z:F4},own={x.rows.Length},near={Need(x.center)}").Concat(new[]{$"A={A.id}@{A.center}; B={B2.id}@{B2.center}; C={C.id}@{C.center}; separation={Vector3.Distance(A.center,B2.center):F3}; onlyA={NeedOnly(A.center,B2.center)}; onlyB={NeedOnly(B2.center,A.center)}"}));
  Stage("before");int a1=Add(A.center);Check(Move(a1,A.center),"A source unready");Refresh();Stage("A",A.center);int b1=Add(B2.center);Check(Move(b1,B2.center),"B source unready");Refresh();Stage("A+B",A.center,B2.center);int c1=Add(C.center);Check(Move(c1,C.center),"C source unready");Refresh();Stage("A+B+C",A.center,B2.center,C.center);Drop(a1);Refresh();Stage("B+C",B2.center,C.center);Drop(c1);Refresh();Stage("B_only",B2.center);if(B)Check(all.Any(x=>D2(x.box,A.center)<=128*128&&D2(x.box,B2.center)>280*280&&!x.collider.enabled),"removing A didn't free its exclusive region");
  // Duplicate spatial interest must share collider, not allocate a duplicate. Leaving one source does not disable shared area.
  int overlap1=Add(B2.center);Check(Move(overlap1,B2.center),"overlap source unready");Refresh();Drop(b1);Refresh();Stage("B_overlap_remains",B2.center);
  // Switch same source to another house and verify existing source remains active independently.
  var a2=Add(A.center);Check(Move(a2,A.center),"A return unready");Refresh();Check(Move(overlap1,C.center),"B moved to C unready");Refresh();Stage("A+C_moved",A.center,C.center);
  // Invalid source fail-open: never leave old colliders off under unknown geometry.
  var invalid=Add(new Vector3(float.NaN,2,0));if(B)Check(!Move(invalid,new Vector3(float.NaN,2,0)),"invalid source reported ready");Refresh();Stage("invalid_fail_open");Drop(invalid);Refresh();Stage("A+C_after_invalid",A.center,C.center);
  Drop(overlap1);Drop(a2);Refresh();Stage("all_released");
  // Each known house receives a real near request; exact narrow ray through each admitted MeshCollider compared to baseline.
  foreach(var g in groups){int h=Add(g.center);Check(Move(h,g.center),"house unready "+g.id);Refresh();Stage("probe_"+g.id,g.center);Probe(g);Drop(h);Refresh();}
  Stage("final_release");output.Close();rays.Close();D.Log($"PHYSICS_POSITIVE_UNION_PASS candidate={B}");w.Clear();Check(w.LoadedCount==0,"clear orphan");SessionState.EraseBool(Key);EditorApplication.update-=Step;EditorApplication.Exit(0);
 }catch(Exception e){D.LogException(e);output?.Close();rays?.Close();SessionState.EraseBool(Key);EditorApplication.update-=Step;EditorApplication.Exit(8);}}
}
