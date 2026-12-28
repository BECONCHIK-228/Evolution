using System;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using System.Security.Cryptography;
using UnityEngine;
using UnityEngine.Rendering;

namespace Panos.City
{
    // Bounded 275m continuation, split on the actual world tile boundary.
    // Original Roads, CityData, ManualEdits, buildings and StreetHistory remain.
    public sealed partial class CityChunk
    {
        public const string MinersStagePreference="Panos.MinersSouthStage.Enabled";
        private const float MinersStart=400f, MinersEnd=675f;
        private const float MinersLegacyTransition=30f;
        private static readonly Vector2Int MinersNorthCell=new(0,1),MinersSouthCell=new(0,0);
        private const string MinersNorthAsset="Kemerovo/MinersSouthStage_01",MinersSouthAsset="Kemerovo/MinersSouthStage_00";
        private bool minersStageActive,minersBypass;
        public bool MinersSouthStageActive=>minersStageActive;
        private static readonly HashSet<string> MinersIDs=new(){
            "222115135488","258312744960","194209122304","194209118208","194209140736",
            "194209134592","191038893056","194209124352","1456583257088",
            "1411319312384","1456583255040","1456583259136"};
        private static readonly Dictionary<string,(float minT,float maxT,float minX,float maxX)> MinersCuts=new(){
            {"194209122304",(420f,434f,-1000,29.5f)}, // east at t427
            {"194209118208",(442f,459f,-27f,1000)}, // west at t451
            {"194209140736",(467f,484f,-1000,30.5f)}, // east at t475
            {"194209134592",(574f,587f,-1000,30f)},  // east at t581
            {"191038893056",(600f,618f,-23f,1000)}, // west at t609
            {"194209124352",(625f,639f,-1000,30.5f)}, // east at t632
            {"1456583259136",(520f,540f,-26f,1000)} // short pedestrian link
        };
        private static readonly Dictionary<(int cellY,string id),(byte kind,float width,int count,(int index,Vector3 point)[] samples)> MinersExpected=new(){
            {(0,"191038893056"),((byte)1,3.5000000f,14,new (int,Vector3)[]{(0,new Vector3(370.5462952f,0,865.6466064f)),(1,new Vector3(365.4623413f,0,868.2626343f)),(2,new Vector3(360.3783875f,0,870.8786011f)),(3,new Vector3(358.6711121f,0,871.6356201f)),(4,new Vector3(353.6440735f,0,873.8508911f)),(5,new Vector3(350.7100525f,0,877.9251709f)),(6,new Vector3(349.7615356f,0,884.2704468f)),(7,new Vector3(348.5775146f,0,891.8485107f)),(8,new Vector3(347.3934631f,0,899.4266357f)),(9,new Vector3(346.2094116f,0,907.0047607f)),(10,new Vector3(345.0253906f,0,914.5828857f)),(11,new Vector3(346.5408630f,0,922.3195801f)),(12,new Vector3(348.0563660f,0,930.0563354f)),(13,new Vector3(349.5718384f,0,937.7930908f))})},
            {(0,"194209118208"),((byte)1,3.5000000f,6,new (int,Vector3)[]{(0,new Vector3(424.5669556f,0,1024.0000000f)),(1,new Vector3(425.2176819f,0,1017.1419678f)),(2,new Vector3(430.0360413f,0,1014.3645630f)),(3,new Vector3(434.8544006f,0,1011.5870972f)),(4,new Vector3(440.4157715f,0,1008.3142700f)),(5,new Vector3(445.9771118f,0,1005.0415039f))})},
            {(0,"194209122304"),((byte)1,3.5000000f,15,new (int,Vector3)[]{(0,new Vector3(553.2458496f,0,959.3668823f)),(4,new Vector3(520.9766846f,0,976.9732666f)),(5,new Vector3(512.9094238f,0,981.3748779f)),(6,new Vector3(507.8349609f,0,984.1690063f)),(7,new Vector3(502.7604980f,0,986.9631348f)),(8,new Vector3(501.1733398f,0,989.6125488f)),(9,new Vector3(502.3558044f,0,993.4642334f)),(10,new Vector3(506.4912415f,0,1001.4458618f)),(11,new Vector3(498.0938721f,0,1005.4348145f)),(12,new Vector3(489.6965332f,0,1009.4237671f)),(13,new Vector3(481.2991638f,0,1013.4127808f)),(14,new Vector3(472.7816467f,0,1017.4536743f))})},
            {(0,"194209124352"),((byte)1,3.5000000f,22,new (int,Vector3)[]{(0,new Vector3(321.0157471f,0,743.1166382f)),(8,new Vector3(369.4822388f,0,751.2581787f)),(9,new Vector3(374.2620850f,0,759.8905640f)),(10,new Vector3(379.0419617f,0,768.5229492f)),(11,new Vector3(383.8218079f,0,777.1552734f)),(12,new Vector3(388.6016541f,0,785.7876587f)),(13,new Vector3(393.3815002f,0,794.4199829f)),(14,new Vector3(398.1613464f,0,803.0523682f)),(15,new Vector3(402.9411926f,0,811.6846924f)),(16,new Vector3(407.7210693f,0,820.3170776f)),(17,new Vector3(399.4817810f,0,824.7142334f)),(18,new Vector3(391.2424927f,0,829.1113892f)),(19,new Vector3(383.0032043f,0,833.5084839f)),(20,new Vector3(378.1247864f,0,836.0187378f)),(21,new Vector3(373.2463379f,0,838.5290527f))})},
            {(0,"194209134592"),((byte)1,3.5000000f,38,new (int,Vector3)[]{(0,new Vector3(432.6981506f,0,866.6262207f)),(1,new Vector3(432.8847046f,0,858.1491699f)),(2,new Vector3(433.0712280f,0,849.6721802f)),(3,new Vector3(441.5823975f,0,845.3158569f)),(19,new Vector3(498.0717468f,0,948.2961426f)),(20,new Vector3(489.8814697f,0,952.5847168f)),(21,new Vector3(481.6911926f,0,956.8733521f)),(22,new Vector3(477.2372742f,0,948.6690674f)),(23,new Vector3(472.7833862f,0,940.4647827f)),(24,new Vector3(468.3294678f,0,932.2604980f)),(25,new Vector3(463.8755493f,0,924.0562134f)),(26,new Vector3(459.4216309f,0,915.8519287f)),(27,new Vector3(454.9677124f,0,907.6476440f)),(28,new Vector3(450.5137939f,0,899.4433594f)),(29,new Vector3(446.0599060f,0,891.2390747f)),(30,new Vector3(441.6059875f,0,883.0347900f)),(31,new Vector3(437.1520691f,0,874.8305054f)),(32,new Vector3(432.6981506f,0,866.6262207f)),(33,new Vector3(423.9508972f,0,870.7338867f)),(34,new Vector3(415.2036438f,0,874.8416138f)),(35,new Vector3(406.4563904f,0,878.9493408f)),(36,new Vector3(401.6222229f,0,881.1367798f)),(37,new Vector3(396.7880554f,0,883.3242188f))})},
            {(0,"194209140736"),((byte)1,3.5000000f,6,new (int,Vector3)[]{(0,new Vector3(481.6911926f,0,956.8733521f)),(1,new Vector3(473.6584778f,0,961.4671021f)),(2,new Vector3(465.6257629f,0,966.0609131f)),(3,new Vector3(457.5930481f,0,970.6547241f)),(4,new Vector3(452.6671753f,0,973.4766846f)),(5,new Vector3(447.7413330f,0,976.2986450f))})},
            {(0,"222115135488"),((byte)2,9.0000000f,96,new (int,Vector3)[]{(0,new Vector3(56.3850021f,0,256.6148682f)),(63,new Vector3(335.2604675f,0,769.1382446f)),(64,new Vector3(340.0086975f,0,777.8120728f)),(65,new Vector3(344.7569275f,0,786.4859009f)),(66,new Vector3(349.5051575f,0,795.1597900f)),(67,new Vector3(354.2533875f,0,803.8336182f)),(68,new Vector3(359.0016479f,0,812.5074463f)),(69,new Vector3(363.7498779f,0,821.1813354f)),(70,new Vector3(368.4981079f,0,829.8551636f)),(71,new Vector3(373.2463379f,0,838.5290527f)),(72,new Vector3(377.1699524f,0,845.9948730f)),(73,new Vector3(381.0935669f,0,853.4607544f)),(74,new Vector3(385.0171814f,0,860.9266357f)),(75,new Vector3(388.9407959f,0,868.3924561f)),(76,new Vector3(392.8644409f,0,875.8583374f)),(77,new Vector3(396.7880554f,0,883.3242188f)),(78,new Vector3(399.7916260f,0,888.9347534f)),(79,new Vector3(403.6520081f,0,895.8004150f)),(80,new Vector3(407.5123901f,0,902.6660767f)),(81,new Vector3(411.3727722f,0,909.5317383f)),(82,new Vector3(415.2331543f,0,916.3973999f)),(83,new Vector3(419.8771667f,0,924.9547119f)),(84,new Vector3(424.5212097f,0,933.5120239f)),(85,new Vector3(429.1652222f,0,942.0693359f)),(86,new Vector3(433.8092651f,0,950.6267090f)),(87,new Vector3(438.4532776f,0,959.1840210f)),(88,new Vector3(443.0972900f,0,967.7413330f)),(89,new Vector3(447.7413330f,0,976.2986450f)),(90,new Vector3(452.7493896f,0,984.5296631f)),(91,new Vector3(457.7574463f,0,992.7606812f)),(92,new Vector3(462.7655334f,0,1000.9916382f)),(93,new Vector3(467.7735901f,0,1009.2226562f)),(94,new Vector3(472.7816467f,0,1017.4536743f)),(95,new Vector3(476.1418762f,0,1024.0000000f))})},
            {(0,"258312744960"),((byte)2,9.0000000f,97,new (int,Vector3)[]{(0,new Vector3(456.2411804f,0,1024.0000000f)),(1,new Vector3(452.8198242f,0,1017.6804810f)),(2,new Vector3(449.3984680f,0,1011.3609619f)),(3,new Vector3(445.9771118f,0,1005.0415039f)),(4,new Vector3(441.9133301f,0,997.5199585f)),(5,new Vector3(437.8495483f,0,989.9984741f)),(6,new Vector3(433.7857666f,0,982.4769287f)),(7,new Vector3(429.7219849f,0,974.9553833f)),(8,new Vector3(425.6582031f,0,967.4338989f)),(9,new Vector3(421.5944214f,0,959.9123535f)),(10,new Vector3(417.2748108f,0,951.9557495f)),(11,new Vector3(412.9551697f,0,943.9991455f)),(12,new Vector3(408.6355591f,0,936.0425415f)),(13,new Vector3(404.3159485f,0,928.0859985f)),(14,new Vector3(399.9963379f,0,920.1293945f)),(15,new Vector3(395.6767273f,0,912.1727905f)),(16,new Vector3(391.3571167f,0,904.2161865f)),(17,new Vector3(387.0375061f,0,896.2595825f)),(18,new Vector3(382.9147034f,0,888.6063232f)),(19,new Vector3(378.7919006f,0,880.9530640f)),(20,new Vector3(374.6690979f,0,873.2998047f)),(21,new Vector3(370.5462952f,0,865.6466064f)),(22,new Vector3(365.7943115f,0,856.8551025f)),(23,new Vector3(361.0423279f,0,848.0635986f)),(24,new Vector3(356.2903748f,0,839.2720947f)),(25,new Vector3(351.5383911f,0,830.4805908f)),(26,new Vector3(347.0799866f,0,822.2763062f)),(27,new Vector3(342.6215515f,0,814.0720215f)),(28,new Vector3(338.1631165f,0,805.8677368f)),(29,new Vector3(333.7047119f,0,797.6634521f)),(30,new Vector3(329.2462769f,0,789.4591675f)),(31,new Vector3(324.7878418f,0,781.2548828f)),(32,new Vector3(320.3294373f,0,773.0505981f)),(96,new Vector3(38.5089912f,0,253.6537476f))})},
            {(0,"1411319312384"),((byte)0,1.8000000f,51,new (int,Vector3)[]{(0,new Vector3(262.1077576f,0,608.8758545f)),(18,new Vector3(345.0909119f,0,764.2229614f)),(19,new Vector3(349.8299561f,0,772.8836060f)),(20,new Vector3(354.5690002f,0,781.5443115f)),(21,new Vector3(359.3080444f,0,790.2050171f)),(22,new Vector3(364.0470581f,0,798.8657227f)),(23,new Vector3(368.7861023f,0,807.5264282f)),(24,new Vector3(373.5251465f,0,816.1871338f)),(25,new Vector3(378.2641907f,0,824.8477783f)),(26,new Vector3(383.0032043f,0,833.5084839f)),(27,new Vector3(386.9120789f,0,841.0819702f)),(28,new Vector3(390.8209534f,0,848.6554565f)),(29,new Vector3(394.7297974f,0,856.2288818f)),(30,new Vector3(398.6386719f,0,863.8023682f)),(31,new Vector3(402.5475464f,0,871.3758545f)),(32,new Vector3(406.4563904f,0,878.9493408f)),(33,new Vector3(409.0742493f,0,883.6136475f)),(34,new Vector3(413.9261169f,0,892.3177490f)),(35,new Vector3(418.7780151f,0,901.0218506f)),(36,new Vector3(423.6298828f,0,909.7259521f)),(37,new Vector3(428.4817810f,0,918.4300537f)),(38,new Vector3(433.3336487f,0,927.1342163f)),(39,new Vector3(438.1855164f,0,935.8383179f)),(40,new Vector3(443.0374146f,0,944.5424194f)),(41,new Vector3(447.8892822f,0,953.2465210f)),(42,new Vector3(452.7411804f,0,961.9506226f)),(43,new Vector3(457.5930481f,0,970.6547241f)),(44,new Vector3(462.3342590f,0,979.2063599f)),(45,new Vector3(467.0755005f,0,987.7579346f)),(46,new Vector3(471.8167114f,0,996.3095703f)),(47,new Vector3(476.5579224f,0,1004.8611450f)),(48,new Vector3(481.2991638f,0,1013.4127808f)),(49,new Vector3(484.1779785f,0,1018.7063599f)),(50,new Vector3(487.0567932f,0,1024.0000000f))})},
            {(0,"1456583255040"),((byte)0,1.8000000f,21,new (int,Vector3)[]{(0,new Vector3(358.6711121f,0,871.6356201f)),(1,new Vector3(362.9440918f,0,879.4085083f)),(2,new Vector3(367.2170715f,0,887.1814575f)),(3,new Vector3(371.4900513f,0,894.9543457f)),(4,new Vector3(375.7630310f,0,902.7272949f)),(5,new Vector3(379.5810242f,0,910.0031738f)),(6,new Vector3(383.3990479f,0,917.2790527f)),(7,new Vector3(387.2170715f,0,924.5549316f)),(8,new Vector3(391.0350952f,0,931.8307495f)),(9,new Vector3(394.8531189f,0,939.1066284f)),(10,new Vector3(399.2976990f,0,947.1600342f)),(11,new Vector3(403.7422791f,0,955.2134399f)),(12,new Vector3(408.1868896f,0,963.2667847f)),(13,new Vector3(412.6314697f,0,971.3201904f)),(14,new Vector3(417.0760498f,0,979.3735962f)),(15,new Vector3(421.5206299f,0,987.4269409f)),(16,new Vector3(425.9652405f,0,995.4803467f)),(17,new Vector3(430.4098206f,0,1003.5336914f)),(18,new Vector3(434.8544006f,0,1011.5870972f)),(19,new Vector3(438.1878967f,0,1017.7935791f)),(20,new Vector3(441.5213623f,0,1024.0000000f))})},
            {(0,"1456583257088"),((byte)0,1.8000000f,8,new (int,Vector3)[]{(0,new Vector3(375.7630310f,0,902.7272949f)),(1,new Vector3(381.4002686f,0,899.4934082f)),(2,new Vector3(387.0375061f,0,896.2595825f)),(3,new Vector3(392.7790527f,0,892.9645386f)),(4,new Vector3(396.0229187f,0,891.1054688f)),(5,new Vector3(399.7916260f,0,888.9347534f)),(6,new Vector3(404.4329224f,0,886.2741699f)),(7,new Vector3(409.0742493f,0,883.6136475f))})},
            {(0,"1456583259136"),((byte)0,1.8000000f,7,new (int,Vector3)[]{(0,new Vector3(394.8531189f,0,939.1066284f)),(1,new Vector3(387.0596313f,0,943.6040039f)),(2,new Vector3(379.2661438f,0,948.1013184f)),(3,new Vector3(378.3113098f,0,949.8935547f)),(4,new Vector3(374.3845520f,0,952.2201538f)),(5,new Vector3(378.7982178f,0,959.7008667f)),(6,new Vector3(376.5091858f,0,961.0478516f))})},
            {(1,"194209118208"),((byte)1,3.5000000f,7,new (int,Vector3)[]{(0,new Vector3(428.4172668f,0,54.0674095f)),(1,new Vector3(424.6833496f,0,46.0968971f)),(2,new Vector3(420.9494324f,0,38.1263847f)),(3,new Vector3(421.8538208f,0,28.5947876f)),(4,new Vector3(422.7582092f,0,19.0631924f)),(5,new Vector3(423.6625671f,0,9.5315962f)),(6,new Vector3(424.5669556f,0,0.0000000f))})},
            {(1,"222115135488"),((byte)2,9.0000000f,17,new (int,Vector3)[]{(0,new Vector3(476.1418762f,0,0.0000000f)),(1,new Vector3(480.4759521f,0,8.4435768f)),(2,new Vector3(484.8100281f,0,16.8871536f)),(3,new Vector3(489.1441040f,0,25.3307323f)),(4,new Vector3(493.4781799f,0,33.7743073f)),(16,new Vector3(545.4871216f,0,135.0972290f))})},
            {(1,"258312744960"),((byte)2,9.0000000f,17,new (int,Vector3)[]{(0,new Vector3(527.5858154f,0,134.0508270f)),(11,new Vector3(479.0675354f,0,42.1620026f)),(12,new Vector3(474.5022583f,0,33.7296028f)),(13,new Vector3(469.9369812f,0,25.2972012f)),(14,new Vector3(465.3717041f,0,16.8648014f)),(15,new Vector3(460.8064575f,0,8.4324007f)),(16,new Vector3(456.2411804f,0,0.0000000f))})},
            {(1,"1411319312384"),((byte)0,1.8000000f,16,new (int,Vector3)[]{(0,new Vector3(487.0567932f,0,0.0000000f)),(1,new Vector3(491.7396851f,0,8.6109753f)),(2,new Vector3(496.4225464f,0,17.2219505f)),(3,new Vector3(501.1054382f,0,25.8329258f)),(15,new Vector3(559.6829834f,0,121.0931778f))})},
            {(1,"1456583255040"),((byte)0,1.8000000f,18,new (int,Vector3)[]{(0,new Vector3(441.5213623f,0,0.0000000f)),(1,new Vector3(445.8536682f,0,8.0661039f)),(2,new Vector3(450.1859741f,0,16.1322079f)),(3,new Vector3(454.5182495f,0,24.1983128f)),(4,new Vector3(458.8505554f,0,32.2644157f)),(5,new Vector3(463.1828613f,0,40.3305206f)),(6,new Vector3(466.5089111f,0,49.6591377f)),(17,new Vector3(511.8344421f,0,136.2549591f))})},
        };
        private static readonly Dictionary<string,Vector3[]> PreviousMinersAxes=new(){
        };
        private static CityData minersCheckedData;
        private static bool minersBaseValid;

        // Verify both tiles from the same immutable dataset, not LoadedChunk:
        // the neighboring chunk may not be inserted into CityWorld.loaded yet.
        private static bool MinersRawBaseValid(CityData data)
        {
            if(ReferenceEquals(data,minersCheckedData))return minersBaseValid;
            minersCheckedData=data;minersBaseValid=false;
            try
            {
                foreach(var tile in new[]{MinersNorthCell,MinersSouthCell})
                {
                    using var reader=data.Open(tile);
                    if(reader==null)return false;
                    reader.BaseStream.Position+=(CityData.TerrainSteps+1)*(CityData.TerrainSteps+1)*sizeof(float);
                    int water=reader.ReadInt32();
                    if(water<0||water>10000000)return false;
                    reader.BaseStream.Position+=(long)water*3*3*sizeof(float);
                    int roadCount=reader.ReadInt32(),matched=0;
                    if(roadCount<0||roadCount>1000000)return false;
                    for(int i=0;i<roadCount;i++)
                    {
                        string id=reader.ReadInt64().ToString();
                        float width=reader.ReadSingle();byte kind=reader.ReadByte();int n=reader.ReadUInt16();
                        if(!MinersExpected.TryGetValue((tile.y,id),out var exp))
                        {
                            reader.BaseStream.Position+=(long)n*3*sizeof(float);continue;
                        }
                        if(n!=exp.count||kind!=exp.kind||Mathf.Abs(width-exp.width)>.001f)return false;
                        var pts=new Vector3[n];for(int j=0;j<n;j++)pts[j]=OnPlane(ReadPoint(reader));
                        foreach(var p in exp.samples)if(Vector3.Distance(pts[p.index],p.point)>.045f)return false;
                        matched++;
                    }
                    if(matched!=MinersExpected.Keys.Count(k=>k.cellY==tile.y))return false;
                }
                minersBaseValid=true;return true;
            }
            catch(Exception e)
            {
                Debug.LogWarning($"Шахтёров юг: исходные тайлы не проверены ({e.Message}). Сохранён исходный слой.");
                return false;
            }
        }

        // Two previously hand-authored Raduga profiles and two existing aligned
        // source axes must still be exactly the ones at the r4/r5 socket.
        private static bool PreviousMinersManualMatches(CityOverrides edits)
        {
            var a=edits.roads.Find(r=>r.cell==MinersNorthCell&&r.id==StageNorthId);
            var b=edits.roads.Find(r=>r.cell==MinersNorthCell&&r.id==StageSouthId);
            bool Match(CityOverrides.Road r,Vector3[] points)=>r!=null&&!r.pavement.Active&&!r.walk.Active&&
                StageMatches(new Road{Id=r.id,Points=RoadPoints(r),Width=r.width,Profile=r.profile},points);
            if(!Match(a,StageExpectedA)||!Match(b,StageExpectedB))return false;
            foreach(var pair in PreviousMinersAxes)
            {
                var r=edits.roads.Find(v=>v.cell==MinersNorthCell&&v.id==pair.Key);
                if(r==null||r.profile!=null||r.pavement.Active||r.walk.Active||Mathf.Abs(r.width-9f)>.001f||
                    r.points==null||r.points.Length!=pair.Value.Length)return false;
                var pts=RoadPoints(r);
                for(int i=0;i<pts.Length;i++)if(Vector3.Distance(pts[i],pair.Value[i])>.035f)return false;
            }
            return true;
        }

        private static bool ExactMinersAsset(TextAsset asset,string hash)
        {
            if(!asset)return false;
            using var sha=SHA256.Create();
            return BitConverter.ToString(sha.ComputeHash(asset.bytes)).Replace("-","").ToLowerInvariant()==hash;
        }

        private static Vector3 MinersReference(Vector3 local,Vector2Int cell)=>
            local+CityData.Origin(cell)-CityData.Origin(MinersNorthCell);

        private bool MinersEligible(CityOverrides edits,CityData data)
        {
#if UNITY_EDITOR
            if(!UnityEditor.EditorPrefs.GetBool(MinersStagePreference,true)||
                !UnityEditor.EditorPrefs.GetBool(SouthStagePreference,true)||
                !UnityEditor.EditorPrefs.GetBool(JunctionStagePreference,true))return false;
#endif
            if(Cell!=MinersNorthCell&&Cell!=MinersSouthCell)return false;
            if(Cell==MinersNorthCell&&!junctionActive)return false;
            if(!edits||edits.raduga==null||!edits.raduga.enabled||!Nearly(edits.raduga.start,0)||
                !edits.raduga.tramTracks||!edits.raduga.sidewalks||!edits.raduga.markings||
                !edits.raduga.contactWires||!edits.raduga.streetLights)return false;
            if(!MinersRawBaseValid(data)||!PreviousMinersManualMatches(edits))return false;
            // Keep previous tested payloads; a missing/edited asset cannot leave
            // only the southern tile active with a mismatched old northern end.
            if(!ExactMinersAsset(Resources.Load<TextAsset>("Kemerovo/RadugaSouthStage"),
                "1e5f4efef1fda8d288eea4e29f1b178cee93807645624568294fb522ac9a0ad9")||
                !ExactMinersAsset(Resources.Load<TextAsset>("Kemerovo/TsimlyanskayaStage"),
                "ade4cc04e654e31bc5050938138ed1d5ebe9edeb9a3be6117870580efaa9636d"))return false;
            // Check global overrides for both tiles before either suppresses
            // original meshes, including changes to the earlier seam. Explicit
            // road edits always win; no broad deletion or overwriting.
            bool Conflicts(CityOverrides source)
            {
                if(!source)return false;
                foreach(var r in source.roads)
                {
                    if(r.cell!=MinersNorthCell&&r.cell!=MinersSouthCell)continue;
                    if(MinersIDs.Contains(r.id)||(r.cell==MinersNorthCell&&
                        (StageSideRoads.Contains(r.id)||JunctionIdSet.Contains(r.id))&&r.id!=RadugaNorth&&r.id!=RadugaSouth))return true;
                    if(r.id==StageNorthId||r.id==StageSouthId)continue;
                    if(!r.id.StartsWith("manual-")||r.points==null||r.points.Length<2)continue;
                    var pts=RoadPoints(r);
                    for(int j=1;j<pts.Length;j++)
                    {
                        var a=MinersReference(pts[j-1],r.cell);var b=MinersReference(pts[j],r.cell);
                        if(StageClip(a,b,0,MinersEnd,-36,36,out _,out _)||
                            StageClip(a,b,255,291,JunctionWest-2,JunctionEast+2,out _,out _))return true;
                    }
                }
                return false;
            }
            if(Conflicts(edits)||(!ReferenceEquals(edits,overrides)&&Conflicts(overrides)))return false;
            foreach(var pair in MinersExpected.Where(p=>p.Key.cellY==Cell.y))
            {
                var r=Roads.Find(x=>x.Id==pair.Key.id);var exp=pair.Value;
                if(r==null||r.Profile!=null||r.Points.Length!=exp.count||r.Kind!=exp.kind||!Nearly(r.Width,exp.width,.001f))return false;
                foreach(var p in exp.samples)if(Vector3.Distance(r.Points[p.index],p.point)>.045f)return false;
            }
            return true;
        }

        // The existing RoadKit/Glass asset is opaque URP Lit. Use one owned
        // runtime material per chunk, never change the shared project asset.
        private Material minersOwnedGlass;
        private Material MinersTransparentGlass(Material fallback)
        {
            if(minersOwnedGlass)return minersOwnedGlass;
            var source=Resources.Load<Material>("RoadKit/Materials/Glass");
            if(!source)source=fallback;
            var m=new Material(source){name="Шахтёров · прозрачное стекло (runtime)",hideFlags=HideFlags.DontSave};
            void Set(string property,float value){if(m.HasProperty(property))m.SetFloat(property,value);}
            Set("_Surface",1);Set("_Blend",0);Set("_SrcBlend",(float)BlendMode.SrcAlpha);
            Set("_DstBlend",(float)BlendMode.OneMinusSrcAlpha);
            Set("_SrcBlendAlpha",(float)BlendMode.One);Set("_DstBlendAlpha",(float)BlendMode.OneMinusSrcAlpha);
            Set("_ZWrite",0);Set("_AlphaClip",0);Set("_AlphaToMask",0);Set("_CastShadows",0);
            Set("_BlendModePreserveSpecular",0);Set("_QueueOffset",0);
            m.SetOverrideTag("RenderType","Transparent");
            m.EnableKeyword("_SURFACE_TYPE_TRANSPARENT");
            m.DisableKeyword("_ALPHATEST_ON");m.DisableKeyword("_ALPHAPREMULTIPLY_ON");m.DisableKeyword("_ALPHAMODULATE_ON");
            m.SetShaderPassEnabled("ShadowCaster",false);m.SetShaderPassEnabled("DepthOnly",false);
            m.renderQueue=(int)RenderQueue.Transparent;
            minersOwnedGlass=m;return m;
        }
        private void ReleaseMinersGlass()
        {
            if(!minersOwnedGlass)return;
            if(Application.isPlaying)Destroy(minersOwnedGlass);else DestroyImmediate(minersOwnedGlass);
            minersOwnedGlass=null;
        }

        private void PrepareMinersSouthStage(CityOverrides edits,Material[] palette,PhysicsMaterial[] physics,bool collision,CityData data)
        {
            if(!MinersEligible(edits,data))return;
            var north=Resources.Load<TextAsset>(MinersNorthAsset);var south=Resources.Load<TextAsset>(MinersSouthAsset);
            if(!north||!south)return;
            StagePart[] parts;
            try
            {
                // Both files decode before either tile replaces its original
                // road geometry. No reliance on chunk construction order.
                var n=ReadStage(north);var s=ReadStage(south);
                parts=Cell==MinersNorthCell?n:s;
            }
            catch(Exception e){Debug.LogError($"Шахтёров юг: {e.Message}. Сохранена исходная карта.");return;}
            var root=new GameObject("Шахтёров — южное продолжение · 275 м"){hideFlags=HideFlags.DontSave};
            root.transform.SetParent(transform,false);
            var rotation=Quaternion.LookRotation(StageForward);
            var rootPosition=StageStart+CityData.Origin(MinersNorthCell)-CityData.Origin(Cell);
            root.transform.SetLocalPositionAndRotation(rootPosition,rotation);
            var created=new List<Mesh>();var registered=new List<Collider>();
#if UNITY_EDITOR
            var sourceSegments=new List<(Vector3 a,Vector3 b,Road road)>();
            foreach(var road in Roads.Where(r=>MinersIDs.Contains(r.Id)))
                for(int i=1;i<road.Points.Length;i++)
                {
                    var a=road.Points[i-1];var b=road.Points[i];
                    if(StageClip(MinersReference(a,Cell),MinersReference(b,Cell),MinersStart-3,MinersEnd+3,-39,40,out _,out _))
                        sourceSegments.Add((a,b,road));
                }
            Road Owner(Vector3 local,bool asphalt)
            {
                local.y=0;float best=float.MaxValue;Road owner=null;
                foreach(var segment in sourceSegments)
                {
                    if(asphalt&&segment.road.Kind==0)continue;
                    var d=segment.b-segment.a;if(d.sqrMagnitude<.00001f)continue;
                    var q=segment.a+d*Mathf.Clamp01(Vector3.Dot(local-segment.a,d)/d.sqrMagnitude);
                    float dist=(local-q).sqrMagnitude;if(dist<best){best=dist;owner=segment.road;}
                }
                return owner;
            }
#endif
            try
            {
                foreach(var p in parts)
                {
                    if(!string.IsNullOrEmpty(p.house))throw new InvalidDataException("Слой не должен содержать новые здания.");
                    var mesh=new Mesh{name=p.name,indexFormat=p.vertices.Length>65535?IndexFormat.UInt32:IndexFormat.UInt16};
                    created.Add(mesh);mesh.vertices=p.vertices;mesh.uv=p.uv;mesh.triangles=p.triangles;
                    mesh.RecalculateNormals();mesh.RecalculateBounds();
                    bool isRoad=p.name.StartsWith("road_surface");
                    bool isVerge=p.material=="Grass"&&p.name.StartsWith("outer_verge");
                    string label=isRoad?"Дорожное полотно":isVerge?"Ручное покрытие":p.name;
                    var obj=new GameObject(label){hideFlags=HideFlags.DontSave|HideFlags.NotEditable};
                    obj.transform.SetParent(root.transform,false);
                    obj.AddComponent<MeshFilter>().sharedMesh=mesh;
                    var renderer=obj.AddComponent<MeshRenderer>();
                    var (index,color)=JunctionMaterial(p.material);
                    renderer.sharedMaterial=palette[index];
                    if(p.material=="Glass"||p.material=="GlassDark")
                    {
                        renderer.sharedMaterial=MinersTransparentGlass(palette[index]);
                        color.a=.42f;
                        renderer.shadowCastingMode=ShadowCastingMode.Off;
                    }
                    var block=MaterialProperties(renderer.sharedMaterial);block.SetColor("_BaseColor",color);renderer.SetPropertyBlock(block);
                    if(p.material=="Paint"||p.material=="Yellow"||p.material=="Groove"||p.material.StartsWith("Signal"))
                        renderer.shadowCastingMode=ShadowCastingMode.Off;
                    if(collision&&p.solid)
                    {
                        var collider=obj.AddComponent<MeshCollider>();collider.sharedMesh=mesh;
                        collider.sharedMaterial=physics[p.material=="Grass"?0:2];registered.Add(collider);
                        if(isVerge)Soil.Add(collider);
#if UNITY_EDITOR
                        if(!Application.isPlaying&&p.road)
                        {
                            var faces=new List<(int first,int end,Road road,Vector3[] corners)>(p.triangles.Length/3);
                            for(int i=0;i<p.triangles.Length;i+=3)
                            {
                                var a=rootPosition+rotation*p.vertices[p.triangles[i]];
                                var b=rootPosition+rotation*p.vertices[p.triangles[i+1]];
                                var c=rootPosition+rotation*p.vertices[p.triangles[i+2]];
                                var owner=Owner((a+b+c)/3,isRoad);
                                if(owner!=null)faces.Add((i/3,i/3+1,owner,new[]{a,b,c}));
                            }
                            if(faces.Count>0)roadFaces[collider]=faces;
                        }
#endif
                    }
                }
                ownedMeshes.AddRange(created);minersStageActive=true;
            }
            catch(Exception e)
            {
                foreach(var collider in registered){
                    Soil.Remove(collider);
#if UNITY_EDITOR
                    roadFaces.Remove(collider);
#endif
                }
                if(Application.isPlaying)Destroy(root);else DestroyImmediate(root);
                foreach(var mesh in created)if(Application.isPlaying)Destroy(mesh);else DestroyImmediate(mesh);
                ReleaseMinersGlass();
                Debug.LogError($"Шахтёров юг: {e.Message}. Сохранена исходная карта.");
            }
        }

        // Clip only explicit source IDs and exact selected pieces in reference
        // coordinates. The old editor continues to render all other portions.
        private bool TryRenderMinersSouthStageRoad(Road road,MeshBuffer sidewalks,MeshBuffer streets,MeshBuffer lines)
        {
            if(!minersStageActive||minersBypass||road.Profile!=null||!MinersIDs.Contains(road.Id))return false;
            if(road.Id=="1456583257088")return true; // confirmed crossing replaced
            float minT=MinersStart,maxT=MinersEnd,minX=-1000,maxX=1000;
            if(MinersCuts.TryGetValue(road.Id,out var cut))
            {minT=cut.minT;maxT=cut.maxT;minX=cut.minX;maxX=cut.maxX;}
            bool clipped=false;var pieces=new List<Vector3[]>();var run=new List<Vector3>();
            void Emit(){if(run.Count>=2)pieces.Add(run.ToArray());run.Clear();}
            void Segment(Vector3 a,Vector3 b)
            {
                if((a-b).sqrMagnitude<.0000001f)return;
                if(run.Count>0&&(run[^1]-a).sqrMagnitude>.000001f)Emit();
                if(run.Count==0)run.Add(a);run.Add(b);
            }
            for(int i=1;i<road.Points.Length;i++)
            {
                var a=road.Points[i-1];var b=road.Points[i];
                if(!StageClip(MinersReference(a,Cell),MinersReference(b,Cell),minT,maxT,minX,maxX,out float lo,out float hi))
                {Segment(a,b);continue;}
                clipped=true;
                if(lo>.000001f)Segment(a,Vector3.Lerp(a,b,lo));
                Emit();
                if(hi<.999999f)Segment(Vector3.Lerp(a,b,hi),b);
            }
            Emit();if(!clipped)return false;
            minersBypass=true;
            try
            {
                foreach(var p in pieces)RenderRoad(new Road {Id=road.Id,Kind=road.Kind,Width=road.Width,Points=p},sidewalks,streets,lines);
            }
            finally{minersBypass=false;}
            return true;
        }

        // Match the now physically constrained median track to the unchanged
        // legacy centreline over a short downstream transition only. Original
        // raw rails encroached into the asphalt; no other features are changed.
        private Vector3[] ShiftLegacyMinersTrack(Vector3[] points,int trackIndex)
        {
            if(!minersStageActive||trackIndex>1||points.Length<2)return points;
            float shift=trackIndex==0?-0.821354730f:-0.821354730f;
            float derivative=trackIndex==0?-0.005331652f:-0.005331652f;
            Vector3 Adjust(Vector3 p)
            {
                float t=StageT(p);
                if(t<MinersEnd-.015f||t>MinersEnd+MinersLegacyTransition)return p;
                float u=Mathf.Clamp01((t-MinersEnd)/MinersLegacyTransition);
                float h=(2*u*u*u-3*u*u+1)*shift+(u*u*u-2*u*u+u)*MinersLegacyTransition*derivative;
                return p+StageRight*h;
            }
            var result=new List<Vector3>{Adjust(points[0])};
            for(int i=1;i<points.Length;i++)
            {
                var a=points[i-1];var b=points[i];float l=Mathf.Min(StageT(a),StageT(b)),h=Mathf.Max(StageT(a),StageT(b));
                int n=(l<=MinersEnd+MinersLegacyTransition&&h>=MinersEnd)?
                    Mathf.Max(1,Mathf.CeilToInt(Vector3.Distance(a,b)/1.0f)):1;
                for(int j=1;j<=n;j++)result.Add(Adjust(Vector3.Lerp(a,b,(float)j/n)));
            }
            return result.ToArray();
        }
    }
}
