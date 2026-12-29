using System;
using System.IO;
using System.Collections.Generic;
using System.Linq;
using Panos.City;
using UnityEditor;
using UnityEngine;

namespace Panos.CityEditor
{
    // Scope-only importer builder. Run in isolated Unity snapshot, then copy generated prefab/
    // material assets with meta. It never writes ManualEdits, City.bytes or an open Scene.
    public static class CityFriendshipParkEditor
    {
        private const string root="Assets/Resources/Kemerovo/";
        private const string matFolder=root+"FriendshipParkMaterials";
        private const string churchPath="Assets/City/Buildings/Skorbyashchenskaya56.fbx";
        private const string shopPath="Assets/City/Buildings/ChurchShop56V.fbx";
        private const string parkPath=root+"FriendshipPark.fbx";
        private const string menu="pAnos/Кемерово/";
        private static Material ExactMaterial(string n)
        {
            if(n is "FP_Branches" or "FP_Turf" or "FP_Gravel" or "FP_Brick")
                return AssetDatabase.LoadAssetAtPath<Material>(root+"Friendship"+n[3..]+".mat");
            return AssetDatabase.LoadAssetAtPath<Material>(matFolder+"/"+n+".mat");
        }
        private static readonly (string name,string hex)[] Paints = new[]{
            ("FP_snow","f2efe9"),
            ("FP_wood","572e25"),
            ("FP_oak","6b3726"),
            ("FP_groove","371e1e"),
            ("FP_iron","27282b"),
            ("FP_roof","256450"),
            ("FP_ridge","194537"),
            ("FP_rail","e6e5dc"),
            ("FP_gold","f5bc47"),
            ("FP_eaveBrass","ad9156"),
            ("FP_glass","455963"),
            ("FP_black","242224"),
            ("FP_clay","a65437"),
            ("FP_concrete","aaa9a1"),
            ("FP_tin","b0b8bc"),
            ("FP_bench","5c4036"),
            ("FP_bark","624538"),
            ("FP_bronze","554a41"),
            ("FP_red","ad3732"),
            ("FP_yellow","e8b742"),
            ("FP_orange","df6828"),
            ("FP_play","49716b"),
            ("FP_stone","47474c"),
            ("FP_slate","726e6a"),
            ("FP_rose","c59472"),
            ("FP_sand","e7d4b8"),
            ("FP_soil","674c39"),
            ("FP_pink","de577c"),
            ("FP_foliage","53712a"),
            ("FP_bud","ed9a2c"),
            ("FP_Burgundy","8a424d"),
            ("FP_collision","1b8c20"),
            ("FP_bronzeLight","615549"),
            ("FP_bronzeDark","4b433b"),
            ("FP_granite","38312d"),
            ("FP_bronzeMemorial","4f473d"),
            ("FP_pavingA","c5a976"),
            ("FP_pavingB","d7c6a9"),
            ("FP_pavingC","b98771"),
            ("FP_skate","6c7377"),
            ("FP_plate","908b7e"),
            ("FP_angelBlue","426187"),
            ("FP_pineBark","563e2d"),
            ("FP_concretePale","bfbcb2"),
            ("FP_curb","adaaa0"),
            ("FP_yellowPlay","eab747"),
            ("FP_redPlay","c94431"),
            ("FP_bluePlay","356a94"),
            ("FP_rubber","456b59"),
            ("FP_paleRoof","777875"),
            ("FP_moss","576b3b"),
            ("FP_cream","ebe5d7"),
            ("FP_darkMetal","393c3a"),
            ("FP_leafLight","77933c"),
            ("FP_leafDark","3e5828"),
            ("FP_constructionFence","a2a9a8"),
            ("FP_flowerPot","37786f"),
        };
        private static Color SourceSrgb(string hex)
        {
            if(!ColorUtility.TryParseHtmlString("#"+hex,out var c))throw new InvalidDataException(hex);
            // Unity serialized URP color inputs are sRGB; the renderer applies its own conversion.
            return c;
        }
        public static void BuildAssets()
        {
            if(!AssetDatabase.IsValidFolder(matFolder))
                AssetDatabase.CreateFolder(root.TrimEnd('/'),"FriendshipParkMaterials");
            var shader=Shader.Find("Universal Render Pipeline/Lit");
            if(!shader)throw new InvalidOperationException("URP Lit не найден.");
            // The original Astra cutout/tiled materials were serialized before the
            // texture imports existed, using unresolved texture asset references.
            // Bind the actual imported textures by exact paths and keep these four
            // material asset GUIDs (and every original PNG/meta) intact.
            foreach(var key in new[]{"Branches","Turf","Gravel","Brick"})
            {
                var path=root+"Friendship"+key;
                var texture=AssetDatabase.LoadAssetAtPath<Texture2D>(path+".png");
                var material=AssetDatabase.LoadAssetAtPath<Material>(path+".mat");
                if(!texture||!material)throw new InvalidOperationException("Missing original park material or texture: "+key);
                material.shader=shader;material.SetTexture("_BaseMap",texture);material.SetTexture("_MainTex",texture);
                material.SetColor("_BaseColor",Color.white);material.SetColor("_Color",Color.white);
                bool cutout=key=="Branches";material.SetFloat("_Surface",0);material.SetFloat("_AlphaClip",cutout?1:0);
                material.SetFloat("_Cull",cutout?0:2);material.SetFloat("_Cutoff",cutout?.42f:.5f);
                material.SetFloat("_ZWrite",1);material.SetFloat("_SrcBlend",(float)UnityEngine.Rendering.BlendMode.One);
                material.SetFloat("_DstBlend",(float)UnityEngine.Rendering.BlendMode.Zero);
                material.SetFloat("_Metallic",0);if(cutout)material.SetFloat("_Smoothness",.07f);
                material.DisableKeyword("_SURFACE_TYPE_TRANSPARENT");
                if(cutout)material.EnableKeyword("_ALPHATEST_ON");else material.DisableKeyword("_ALPHATEST_ON");
                material.SetOverrideTag("RenderType",cutout?"TransparentCutout":"Opaque");material.renderQueue=cutout?2450:-1;
                EditorUtility.SetDirty(material);
                if(material.GetTexture("_BaseMap")!=texture||material.mainTexture!=texture)throw new InvalidOperationException("Park texture binding failed: "+key);
                Debug.Log($"FRIENDSHIP_TEXTURE_BINDING_PASS {key} {texture.width}x{texture.height} {AssetDatabase.GetAssetPath(material)}");
            }
            AssetDatabase.SaveAssets();
            var usedNames=new HashSet<string>();
            foreach(var modelPath in new[]{parkPath,churchPath,shopPath})
            {
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
                if(!model)throw new InvalidOperationException("FBX отсутствует "+modelPath);
                foreach(var m in model.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials))
                    if(m)usedNames.Add(m.name);
            }
            foreach(var (name,hex) in Paints)
            {
                if(!usedNames.Contains(name))continue;
                var path=matFolder+"/"+name+".mat";
                var m=AssetDatabase.LoadAssetAtPath<Material>(path);
                if(!m){m=new Material(shader){name=name};AssetDatabase.CreateAsset(m,path);}
                m.shader=shader;
                m.SetColor("_BaseColor",SourceSrgb(hex));
                var k=name[3..];
                m.SetFloat("_Metallic",k=="gold"?.35f:k.StartsWith("bronze",StringComparison.Ordinal)?.34f:
                    k is "roof" or "iron" or "ridge" or "tin" or "rail"?.12f:0f);
                m.SetFloat("_Smoothness",k=="gold"?.64f:k=="glass"?.74f:k.StartsWith("bronze",StringComparison.Ordinal)?.54f:k=="granite"?.60f:k=="plate"?.48f:.28f);
                if(k=="granite" || k=="bronzeMemorial")
                {
                    bool stone=k=="granite";
                    var texPath=root+(stone?"FriendshipMemorialGranite.png":"FriendshipMemorialBronze.png");
                    var tex=AssetDatabase.LoadAssetAtPath<Texture2D>(texPath);
                    if(!tex || tex.width!=256 || tex.height!=256)throw new InvalidOperationException("Missing memorial surface: "+texPath);
                    m.SetTexture("_BaseMap",tex);m.SetTexture("_MainTex",tex);m.SetColor("_BaseColor",Color.white);m.SetColor("_Color",Color.white);
                    m.SetFloat("_Metallic",stone?.04f:.48f);m.SetFloat("_Smoothness",stone?.37f:.28f);
                    if(m.mainTexture!=tex)throw new InvalidOperationException("Memorial surface binding failed: "+texPath);
                    Debug.Log("FRIENDSHIP_MEMORIAL_SURFACE_PASS "+k+" "+texPath);
                }
                EditorUtility.SetDirty(m);
            }
            // Preserve provided texture atlas/URP cutout. Model importer exact material names and readable mesh.
            foreach(var path in new[]{parkPath,churchPath,shopPath})
            {
                var model=AssetDatabase.LoadAssetAtPath<GameObject>(path);
                if(!model)throw new InvalidOperationException("FBX отсутствует "+path);
                var importer=AssetImporter.GetAtPath(path) as ModelImporter;
                if(!importer)throw new InvalidOperationException("Нет импортёра "+path);
                importer.isReadable=true;importer.addCollider=false;importer.bakeAxisConversion=false;
                var all=model.GetComponentsInChildren<MeshRenderer>(true).SelectMany(r=>r.sharedMaterials)
                    .Where(m=>m&&m.name.StartsWith("FP_",StringComparison.Ordinal)).Select(m=>m.name).Distinct().ToArray();
                foreach(var n in all)
                {
                    var mat=ExactMaterial(n);
                    if(!mat)throw new InvalidOperationException("Нет точного материала "+n);
                    importer.AddRemap(new AssetImporter.SourceAssetIdentifier(typeof(Material),n),mat);
                }
                importer.SaveAndReimport();
            }
            MakeHousePrefab(churchPath,root+"FriendshipChurch.prefab");
            MakeHousePrefab(shopPath,root+"FriendshipChurchShop.prefab");
            AssetDatabase.SaveAssets();
            Debug.Log("FRIENDSHIP_ASSETS_PASS: 3 точно ограниченных импортёра, 2 prefab, материалы FP_*. Ручные правки не записаны.");
        }
        private static void MakeHousePrefab(string modelPath,string prefabPath)
        {
            var template=AssetDatabase.LoadAssetAtPath<GameObject>(modelPath);
            var rootObj=new GameObject(Path.GetFileNameWithoutExtension(prefabPath));
            try
            {
                var obj=(GameObject)PrefabUtility.InstantiatePrefab(template);
                obj.transform.SetParent(rootObj.transform,false);
                PrefabUtility.UnpackPrefabInstance(obj,PrefabUnpackMode.Completely,InteractionMode.AutomatedAction);
                int colliders=0;
                foreach(var f in rootObj.GetComponentsInChildren<MeshFilter>(true))
                {
                    if(!f.sharedMesh)continue;
                    var r=f.GetComponent<MeshRenderer>();
                    if(f.sharedMesh.name.Contains("_Collision"))
                    {
                        if(r)r.enabled=false;
                        var c=f.GetComponent<MeshCollider>(); if(!c)c=f.gameObject.AddComponent<MeshCollider>();
                        c.sharedMesh=f.sharedMesh;colliders++;
                        continue;
                    }
                    if(!r)continue;
                    var mats=r.sharedMaterials;
                    for(int i=0;i<mats.Length;i++)
                    {
                        if(!mats[i])continue;
                        var exact=ExactMaterial(mats[i].name);
                        if(exact)mats[i]=exact;
                    }
                    r.sharedMaterials=mats;
                }
                if(colliders==0)throw new InvalidOperationException("Нет физических модулей "+modelPath);
                PrefabUtility.SaveAsPrefabAsset(rootObj,prefabPath);
            }
            finally{UnityEngine.Object.DestroyImmediate(rootObj);}
        }

        private static CityWorld Load()
        {
            var city=UnityEngine.Object.FindFirstObjectByType<CityWorld>();
            if(!city)throw new InvalidOperationException("Сначала откройте карту Кемерово.");
            city.ShowArea(new Vector3(826f,0f,1592f),1);
            city.Rebuild(new Vector2Int(0,1));
            return city;
        }
        [MenuItem(menu+"Переходы по карте/Парк Дружбы народов")]
        public static void Focus()
        {
            Load();var view=SceneView.lastActiveSceneView;
            if(view)view.LookAtDirect(new Vector3(843,6,1587),Quaternion.Euler(22,245,0),45);
            SceneView.RepaintAll();
        }
        [MenuItem(menu+"Детализация/Парк Дружбы народов")]
        public static void Toggle()
        {
            bool enabled=!EditorPrefs.GetBool(CityChunk.FriendshipParkPreference,true);
            EditorPrefs.SetBool(CityChunk.FriendshipParkPreference,enabled);
            Load();SceneView.RepaintAll();
        }
        [MenuItem(menu+"Детализация/Парк Дружбы народов",true)]
        public static bool ToggleValidate()
        {
            Menu.SetChecked(menu+"Детализация/Парк Дружбы народов",EditorPrefs.GetBool(CityChunk.FriendshipParkPreference,true));
            return true;
        }
        private static Vector3 Position(float u,float v,float h)
        {
            const float c=0.8832025363f,s=0.4689917696f;
            // Precise shared frame. See generated raw-axis source and source generator.
            return new Vector3(765.5341f+c*u+s*v,h,1468.4088f-s*u+c*v);
        }
        [MenuItem(menu+"Проверки/Парк Дружбы народов")]
        public static void Verify()
        {
            var city=Load();Physics.SyncTransforms();
            var chunk=city.LoadedChunk(new Vector2Int(0,1));
            if(!chunk||!chunk.FriendshipParkActive)throw new InvalidOperationException("Детализация парка не активна: проверьте наличие ресурсов и исходных осей.");
            var site=chunk.transform.Find(CityChunk.FriendshipParkRootName);
            if(!site)throw new InvalidOperationException("Парк не загружен.");
            var L=site.GetComponentsInChildren<LODGroup>(true);
            if(L.Length<20||L.Any(g=>g.GetLODs().Length!=2))throw new InvalidOperationException("Ошибка LOD растительности.");
            var m=site.GetComponentsInChildren<MeshFilter>(true);
            int marker=0;
            foreach(var f in m.Where(x=>x.sharedMesh&&x.sharedMesh.name.Contains("_Collision")))
            {if(f.GetComponent<MeshRenderer>()?.enabled==true||!f.GetComponent<MeshCollider>())throw new InvalidOperationException("Физический модуль не скрыт: "+f.name);marker++;}
            if(marker<5)throw new InvalidOperationException("Недостаточно физической геометрии.");
            foreach(var id in new[]{"185284924416","199687997440"})
            {
                var h=chunk.Houses.Single(x=>x.Id==id);
                if(!h.Model||h.Model.GetComponentsInChildren<MeshCollider>().Length==0)
                    throw new InvalidOperationException("Нет модели или коллизии "+id);
                if(id=="185284924416"&&h.Height<15f)throw new InvalidOperationException("Неверная высота деревянного храма.");
            }
            var samples=new (float u,float v,float h)[]{
                (-10,119.25f,.094f),(-.8f,135,.094f),(-14,159.8f,.094f),(-17,198.2f,.094f),
                (15,223.4f,.094f),(50,202.71f,.094f),(94,206,.094f),(17.2f,111,.075f),
                (21.5f,89.0f,.075f),(25f,89.43f,.085f),(29.7f,89.43f,.085f),
                (30.475f,89.43f,.245f),(31.405f,89.43f,.725f),(32.85f,89.43f,1.045f),
                (33.655f,89.43f,1.205f),(34.585f,89.43f,1.685f),(35.69f,89.43f,2.165f)
            };
            foreach(var p in samples)
            {
                var pos=Position(p.u,p.v,p.h+0.82f);
                if(!Physics.Raycast(pos,Vector3.down,out var hit,1.3f)||Mathf.Abs(hit.point.y-p.h)>.09f)
                    throw new InvalidOperationException($"Нет покрытия/ступени {p}: {hit.point.y}");
            }
            Debug.Log($"FRIENDSHIP_PARK_PASS: {L.Length} LOD sectors, {marker} physical modules, {samples.Length} surfaces+steps.");
        }
    }
}
