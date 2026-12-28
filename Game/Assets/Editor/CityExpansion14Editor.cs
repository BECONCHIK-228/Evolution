using System;
using System.IO;
using System.Linq;
using System.Collections.Generic;
using System.Security.Cryptography;
using System.Text;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using Panos.City;

namespace Panos.CityEditor
{
    // Builds the fourteen exactly geo-referenced models without mutating unrelated
    // building overrides.  The FBX files remain editable in Blender, while
    // generated prefabs reference shared URP materials and only approved,
    // deliberately simplified physical meshes.
    public static class CityExpansion14Editor
    {
        private const string Base = "Assets/City/Buildings/Expansion14";
        private const string EditsPath = "Assets/City/ManualEdits.asset";
        private const string StalePlaceholderId = "606531412992";
        private static readonly string[] Ids = {"89918273536","89918268416","107817450496","89918289920","100378384384","89918222336","89918212096","606531414016","89918246912","100378354688","100378312704","100378323968","100378306560"};
        private static readonly Vector3[] Pivots = {
            new(590.844299316f,0,1690.995300293f),
            new(589.503723145f,0,1607.371765137f),
            new(662.557006836f,0,1511.714477539f),
            new(599.560974121f,0,1513.200592041f),
            new(514.132995605f,0,1537.796752930f),
            new(470.751861572f,0,1531.941314697f),
            new(528.256103516f,0,1498.907104492f),
            new(570.587524414f,0,1406.094055176f),
            new(452.515411377f,0,1459.895019531f),
            new(397.426696777f,0,1394.839599609f),
            new(364.197662354f,0,1322.080841064f),
            new(406.219268799f,0,1265.830856323f),
            new(370.565246582f,0,1275.977676392f)
        };
        [Serializable] public sealed class Manifest { public ModelSpec[] houses; }
        [Serializable] public sealed class ModelSpec {
            public string id, address, fbx;
            public MaterialSpec[] materials;
            public string[] colliders;
            public int minVisibleMeshes = 1;
        }
        [Serializable] public sealed class MaterialSpec {
            public string name, albedoPath, normalPath;
            public float[] baseColor, emissionColor;
            public float metallic, smoothness = .2f, normalScale = 1f;
        }
        private static string SafeName(string value)
        {
            // Every house has its own material folder: exact source names are
            // already unique. Preserve m_Name and FBX material matching, so Unity
            // does not generate Main Object Name != filename warnings.
            if(string.IsNullOrWhiteSpace(value)||value.Length>96||value.EndsWith(" ")||value.EndsWith(".")||value.Any(c=>char.IsControl(c)||"<>:\"/\\|?*".Contains(c)))
                throw new InvalidDataException("Недопустимое имя материала: "+value);
            return value;
        }
        private static string TexturePath(string input)
        {
            if (string.IsNullOrEmpty(input)) return null;
            var p = input.Replace('\\','/');
            if (p.StartsWith("Game/")) p = p.Substring(5);
            if (!p.StartsWith("Assets/City/Buildings/") || p.Split('/').Any(s=>s==".."))
                throw new InvalidDataException("Неверный путь текстуры квартала: "+input);
            return p;
        }
        private static Texture2D LoadTexture(string path, bool normal)
        {
            path = TexturePath(path);
            if (string.IsNullOrEmpty(path)) return null;
            var imp = AssetImporter.GetAtPath(path) as TextureImporter;
            if (imp == null) throw new InvalidDataException("Не найдена текстура "+path);
            var expected = normal ? TextureImporterType.NormalMap : TextureImporterType.Default;
            bool need = imp.textureType!=expected || imp.sRGBTexture==normal || !imp.mipmapEnabled ||
                imp.wrapMode!=TextureWrapMode.Repeat || imp.filterMode!=FilterMode.Trilinear || imp.anisoLevel!=4;
            if (need)
            {
                imp.textureType = expected; imp.sRGBTexture = !normal; imp.mipmapEnabled = true;
                imp.wrapMode = TextureWrapMode.Repeat; imp.filterMode = FilterMode.Trilinear;
                imp.anisoLevel = 4;
                imp.SaveAndReimport();
            }
            return AssetDatabase.LoadAssetAtPath<Texture2D>(path);
        }
        private static Color ReadColor(float[] rgba, Color fallback)
        {
            if (rgba == null || rgba.Length < 3) return fallback;
            return new Color(rgba[0],rgba[1],rgba[2],rgba.Length>3?rgba[3]:1);
        }
        private static Material CreateMaterial(string houseId, Material imported, MaterialSpec detail)
        {
            string key = detail?.name ?? imported.name;
            string folder = Base+"/Materials/House_"+houseId;
            Directory.CreateDirectory(folder);
            string path = folder+"/"+SafeName(key)+".mat";
            var mat = AssetDatabase.LoadAssetAtPath<Material>(path);
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            if (!shader) throw new InvalidDataException("Не найден URP Lit.");
            var oldColor=imported.HasProperty("_BaseColor")||imported.HasProperty("_Color")?imported.color:Color.white;
            if (!mat){mat=new Material(shader){name=key}; AssetDatabase.CreateAsset(mat,path);}
            mat.shader=shader; mat.name=key;
            mat.color=ReadColor(detail?.baseColor,oldColor);
            var albedo = !string.IsNullOrEmpty(detail?.albedoPath) ? LoadTexture(detail.albedoPath,false) : imported.mainTexture as Texture2D;
            if (albedo) mat.SetTexture("_BaseMap",albedo);
            var normal = LoadTexture(detail?.normalPath,true);
            mat.SetTexture("_BumpMap",normal);
            if(normal){mat.EnableKeyword("_NORMALMAP");mat.SetFloat("_BumpScale",detail.normalScale>0?detail.normalScale:1);}
            else mat.DisableKeyword("_NORMALMAP");
            mat.SetFloat("_Metallic",Mathf.Clamp01(detail?.metallic??0));
            mat.SetFloat("_Smoothness",Mathf.Clamp01(detail?.smoothness??.17f));
            var emission=ReadColor(detail?.emissionColor,Color.black);
            if(emission.maxColorComponent>0){mat.EnableKeyword("_EMISSION");mat.SetColor("_EmissionColor",emission);mat.globalIlluminationFlags=MaterialGlobalIlluminationFlags.RealtimeEmissive;}
            else {mat.DisableKeyword("_EMISSION");mat.SetColor("_EmissionColor",Color.black);}
            EditorUtility.SetDirty(mat);
            return mat;
        }
        private static bool IsCollision(ModelSpec spec, string name, string meshName)
        {
            if(spec.colliders is {Length:>0})
                return spec.colliders.Contains(name)||spec.colliders.Contains(meshName);
            return name.Contains("_Collision",StringComparison.OrdinalIgnoreCase)||meshName.Contains("_Collision",StringComparison.OrdinalIgnoreCase);
        }
        private static GameObject BuildPrefab(ModelSpec spec)
        {
            if(!Ids.Contains(spec.id))throw new InvalidDataException("Неизвестный дом: "+spec.id);
            var fbx=spec.fbx.Replace('\\','/');
            if(fbx.StartsWith("Game/"))fbx=fbx.Substring(5);
            if(!fbx.StartsWith("Assets/City/Buildings/")||fbx.Split('/').Any(s=>s=="..")||!fbx.EndsWith(".fbx",StringComparison.OrdinalIgnoreCase))
                throw new InvalidDataException("Неверный FBX путь "+fbx);
            var importer=AssetImporter.GetAtPath(fbx) as ModelImporter;
            if(!importer)throw new InvalidDataException("FBX отсутствует "+fbx);
            importer.globalScale=1;importer.useFileScale=true; importer.bakeAxisConversion=false;
            importer.addCollider=false; importer.isReadable=true;
            importer.importCameras=false; importer.importLights=false; importer.importAnimation=false;
            importer.SaveAndReimport();
            var asset=AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
            if(!asset)throw new InvalidDataException("Не импортирован "+fbx);
            var sourceMaterials=asset.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials).Where(m=>m).Distinct().ToArray();
            var declared=(spec.materials??Array.Empty<MaterialSpec>()).ToDictionary(x=>x.name,StringComparer.Ordinal);
            if(declared.Keys.Any(k=>!sourceMaterials.Any(m=>m.name==k)))throw new InvalidDataException("Материал манифеста отсутствует в "+fbx+": "+string.Join(", ",declared.Keys.Where(k=>!sourceMaterials.Any(m=>m.name==k))));
            // Texture importer changes can reimport dependent FBX and invalidate the
            // ModelImporter instance. Create ALL scoped materials first, then reacquire
            // the model importer and perform one atomic remap pass. Also apply the
            // exact material references to every prefab renderer, not only FBX metadata.
            var finalMaterials=new Dictionary<string,Material>(StringComparer.Ordinal);
            foreach(var imported in sourceMaterials){
                declared.TryGetValue(imported.name,out var detail);
                if(!finalMaterials.ContainsKey(imported.name))finalMaterials.Add(imported.name,CreateMaterial(spec.id,imported,detail));
            }
            AssetDatabase.SaveAssets();
            importer=AssetImporter.GetAtPath(fbx) as ModelImporter;
            if(!importer)throw new InvalidDataException("Потерян импортер "+fbx);
            foreach(var pair in finalMaterials)importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material),pair.Key),pair.Value);
            importer.SaveAndReimport();
            asset=AssetDatabase.LoadAssetAtPath<GameObject>(fbx);
            var parent=new GameObject("House_"+spec.id);
            try
            {
                var obj=UnityEngine.Object.Instantiate(asset,parent.transform,false);
                obj.name="Model";
                int visible=0,physical=0,vertices=0;
                foreach(var mf in obj.GetComponentsInChildren<MeshFilter>(true))
                {
                    if(!mf.sharedMesh)continue;
                    var rr=mf.GetComponent<MeshRenderer>();
                    if(rr){var slots=rr.sharedMaterials;
                        for(int slot=0;slot<slots.Length;slot++){
                            var original=slots[slot];
                            if(!original||!finalMaterials.TryGetValue(original.name,out var exact))
                                throw new InvalidDataException("Потерян материал "+mf.name+"/"+(original?original.name:"null"));
                            slots[slot]=exact;
                        }
                        rr.sharedMaterials=slots;
                    }
                    if(IsCollision(spec,mf.name,mf.sharedMesh.name))
                    {
                        if(rr)rr.enabled=false;
                        var col=mf.GetComponent<MeshCollider>(); if(!col) col=mf.gameObject.AddComponent<MeshCollider>();
                        col.sharedMesh=mf.sharedMesh;col.convex=false;col.isTrigger=false;
                        ++physical;
                    }
                    else
                    {
                        if(!rr||!rr.enabled)continue;
                        visible++;vertices+=mf.sharedMesh.vertexCount;
                        if(rr.sharedMaterials.Any(m=>!m||m.shader.name!="Universal Render Pipeline/Lit"||!AssetDatabase.GetAssetPath(m).StartsWith(Base+"/Materials/House_"+spec.id+"/",StringComparison.Ordinal)))
                            throw new InvalidDataException("Не внешний URP материал: "+mf.name+" "+spec.id);
                        foreach(var m in rr.sharedMaterials)if(declared.TryGetValue(m.name,out var materialSpec)){
                            if(!string.IsNullOrEmpty(materialSpec.albedoPath)&&AssetDatabase.GetAssetPath(m.GetTexture("_BaseMap"))!=TexturePath(materialSpec.albedoPath))throw new InvalidDataException("Потеряна текстура "+m.name);
                            if(!string.IsNullOrEmpty(materialSpec.normalPath)&&AssetDatabase.GetAssetPath(m.GetTexture("_BumpMap"))!=TexturePath(materialSpec.normalPath))throw new InvalidDataException("Потеряна normal map "+m.name);
                        }
                        if(mf.GetComponent<Collider>())throw new InvalidDataException("Избыточный collider на декоре: "+mf.name);
                    }
                }
                if(visible<Math.Max(1,spec.minVisibleMeshes)||physical<1)
                    throw new InvalidDataException($"Дом {spec.id}: visible={visible} physical={physical}");
                Directory.CreateDirectory(Base+"/Prefabs");
                string prefab=Base+"/Prefabs/House_"+spec.id+".prefab";
                var saved=PrefabUtility.SaveAsPrefabAsset(parent,prefab);
                if(!saved)throw new InvalidDataException("Не создан "+prefab);
                Debug.Log($"EXPANSION14_PREFAB {spec.address} {spec.id} visible={visible} colliders={physical} vertices={vertices} materials={sourceMaterials.Length}");
                return saved;
            }
            finally{UnityEngine.Object.DestroyImmediate(parent);}
        }
        // Only called explicitly in the isolated integration workspace. Refuses
        // to overwrite an unrelated existing override or model assignment.
        public static void Assemble()
        {
            var args=Environment.GetCommandLineArgs();int arg=Array.IndexOf(args,"-buildingManifest");
            if(arg<0||arg+1>=args.Length)throw new InvalidDataException("Укажи -buildingManifest.");
            var input=JsonUtility.FromJson<Manifest>(File.ReadAllText(args[arg+1]));
            if(input?.houses==null||input.houses.Length==0||input.houses.Select(h=>h.id).Distinct().Count()!=input.houses.Length)throw new InvalidDataException("Неполный манифест домов.");
            AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            var edits=AssetDatabase.LoadAssetAtPath<CityOverrides>(EditsPath);
            if(!edits)throw new InvalidDataException("Правки города отсутствуют.");
            foreach(var spec in input.houses)
            {
                var existing=edits.buildings.Find(h=>h.id==spec.id);
                if(existing!=null && (!existing.model || AssetDatabase.GetAssetPath(existing.model)!=Base+"/Prefabs/House_"+spec.id+".prefab"))
                    throw new InvalidDataException("Нельзя перезаписать существующую правку дома "+spec.id);
                var model=BuildPrefab(spec);
                if(existing==null)
                    edits.buildings.Add(new CityOverrides.Building{id=spec.id,model=model,blenderModel=true,rotationY=0,offset=Vector3.zero,modelScale=Vector2.one,modelHeight=0});
                else existing.model=model;
            }
            // The one stale OSM footprint has been independently confirmed by two
            // satellite reviews as open grass, not a roof. Only mark this exact
            // record hidden once all thirteen supplied models are being integrated.
            if(input.houses.Length==Ids.Length&&Ids.All(id=>input.houses.Any(h=>h.id==id))){
                var stale=edits.buildings.Find(h=>h.id==StalePlaceholderId);
                if(stale!=null&&(!stale.deleted||stale.model))throw new InvalidDataException("Нельзя скрывать пользовательскую модель "+StalePlaceholderId);
                if(stale==null)edits.buildings.Add(new CityOverrides.Building{id=StalePlaceholderId,deleted=true});
                Debug.Log("EXPANSION14_STALE_FOOTPRINT_HIDDEN "+StalePlaceholderId);
            }
            EditorUtility.SetDirty(edits); AssetDatabase.SaveAssets(); AssetDatabase.Refresh(ImportAssetOptions.ForceSynchronousImport);
            Debug.Log("EXPANSION14_ASSEMBLE_PASS count="+input.houses.Length);
        }
        private static CityWorld Load()
        {
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city)
            {
                if(!Application.isBatchMode&&!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo())return null;
                EditorSceneManager.OpenScene(CityProject.ScenePath);
                city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            }
            if(!city)throw new InvalidDataException("Карта Кемерова не найдена.");
            city.ShowArea(new Vector3(550,0,1450),1);city.Rebuild(new Vector2Int(0,1));Physics.SyncTransforms();
            return city;
        }
        private static void Frame(Vector3 centre,float size)
        {
            if(!Load())return;
            if(SceneView.lastActiveSceneView)SceneView.lastActiveSceneView.LookAtDirect(centre,Quaternion.Euler(49,-33,0),size);
        }
        public static void Focus()=>Frame(new Vector3(548,4,1450),270);
        [MenuItem("pAnos/Кемерово/Переходы по карте/Шахтёров 85 и Ногинская — западная часть")]
        public static void Focus83()=>Frame(new Vector3(575,4,1590),150);
        [MenuItem("pAnos/Кемерово/Переходы по карте/Цимлянская и Ногинская — восточная часть")]
        public static void Focus81()=>Frame(new Vector3(440,4,1340),145);
        [MenuItem("pAnos/Кемерово/Проверки/Квартал 85–81 — тринадцать зданий и убранный контур")]
        public static void Verify()
        {
            var city=Load(); if(!city)return;
            var chunk=city.LoadedChunk(new Vector2Int(0,1));
            int totalWalls=0,totalRoofs=0,totalVisible=0,totalPhysical=0;
            for(int i=0;i<Ids.Length;i++)
            {
                var house=chunk.Houses.Single(h=>h.Id==Ids[i]);var model=house.Model;
                if(!model || Vector3.Distance(model.position,Pivots[i])>.035f ||
                    Vector3.Distance(model.lossyScale,new Vector3(-1,1,1))>.04f)
                    throw new InvalidDataException("Неверная привязка/масштаб: "+Ids[i]);
                var renderers=model.GetComponentsInChildren<MeshRenderer>(true).Where(r=>r.enabled&&r.gameObject.activeInHierarchy).ToArray();
                var colliders=model.GetComponentsInChildren<MeshCollider>(true).Where(c=>c.enabled).ToArray();
                if(renderers.Length==0||colliders.Length==0||house.Height<1.6f||renderers.SelectMany(r=>r.sharedMaterials).Any(m=>!m||m.shader.name!="Universal Render Pipeline/Lit"||!AssetDatabase.GetAssetPath(m).StartsWith(Base+"/Materials/House_"+Ids[i]+"/",StringComparison.Ordinal)))
                    throw new InvalidDataException("Модель/материалы/коллизия: "+Ids[i]);
                if(colliders.Any(c=>c.isTrigger||!c.sharedMesh||!c.sharedMesh.isReadable||c.GetComponent<MeshRenderer>()?.enabled==true))
                    throw new InvalidDataException("Декоративная или нечитаемая коллизия: "+Ids[i]);
                int wn=0,wh=0,rn=0,rh=0,ghost=0;
                foreach(var ring in house.Rings)for(int j=0;j<ring.Length;j++)
                {
                    var a=ring[j];var b=ring[(j+1)%ring.Length];var length=Vector2.Distance(a,b);
                    if(length<2.1f)continue;
                    var mid=(a+b)*.5f;var edge=(b-a).normalized;var outward=new Vector2(edge.y,-edge.x);
                    if(house.Contains(mid+outward*.25f))outward=-outward;
                    var n=new Vector3(outward.x,0,outward.y);
                    var p=Pivots[i]+new Vector3(mid.x,Mathf.Min(2.1f,house.Height*.5f),mid.y);
                    var hits=Physics.RaycastAll(p+n*1.5f,-n,3.0f).OrderBy(h=>h.distance).ToArray();
                    wn++;
                    if(hits.Any(h=>h.collider.transform.IsChildOf(model)&&Mathf.Abs(h.distance-1.5f)<.85f))wh++;
                    if(hits.Any(h=>h.collider.name=="Фасады" && Mathf.Abs(h.distance-1.5f)<.25f))ghost++;
                }
                for(int r=0;r+2<house.Roof.Length;r+=3)
                {
                    var a=house.Roof[r];var b=house.Roof[r+1];var c=house.Roof[r+2];
                    if(Mathf.Abs((b.x-a.x)*(c.y-a.y)-(b.y-a.y)*(c.x-a.x))<.5f)continue;
                    var m=(a+b+c)/3;var p=Pivots[i]+new Vector3(m.x,house.Height+8,m.y);
                    var hits=Physics.RaycastAll(p,Vector3.down,house.Height+9);
                    rn++;
                    if(hits.Any(h=>h.collider.transform.IsChildOf(model)&&h.point.y>1.1f))rh++;
                    if(hits.Any(h=>h.collider.name=="Крыши" && Mathf.Abs(h.point.y-CityChunk.DefaultHouseHeight)<.04f))ghost++;
                }
                if(wn<3||wh<Mathf.CeilToInt(wn*.8f)||rn<1||rh<Mathf.CeilToInt(rn*.8f)||ghost>0)
                    throw new InvalidDataException($"Дом {Ids[i]} footprint walls={wh}/{wn} roof={rh}/{rn} ghost={ghost}");
                totalWalls+=wh;totalRoofs+=rh;totalVisible+=renderers.Length;totalPhysical+=colliders.Length;
                Debug.Log($"EXPANSION14_HOUSE_PASS {Ids[i]} height={house.Height:F2} walls={wh}/{wn} roof={rh}/{rn} ghost={ghost} visible={renderers.Length} colliders={colliders.Length}");
            }
            if(chunk.Houses.Any(h=>h.Id==StalePlaceholderId))throw new InvalidDataException("Устаревший контур всё ещё отображается.");
            var hidden=city.Edits.buildings.Find(h=>h.id==StalePlaceholderId);
            if(hidden==null||!hidden.deleted||hidden.model)throw new InvalidDataException("Скрытый контур изменён или отсутствует.");
            int cleared=0;foreach(var p in new[]{new Vector3(583.569274902f,8,1396.937988281f), new Vector3(578.981393528f,8,1396.295115298f), new Vector3(585.749237847f,8,1392.850874376f), new Vector3(588.157156277f,8,1397.588653666f), new Vector3(581.393738294f,8,1401.025102186f)}){
                var hits=Physics.RaycastAll(p,Vector3.down,9);
                if(hits.Any(h=>h.collider.name=="Крыши"&&h.point.y>1.0f))throw new InvalidDataException("Коллизия устаревшего контура сохранилась.");
                cleared++;
            }
            Debug.Log($"EXPANSION14_HOUSES_PASS homes=13 hidden=1 hiddenRoofRays={cleared} walls={totalWalls} roof={totalRoofs} visible={totalVisible} colliders={totalPhysical}");
        }
    }
}
