// Route 10 local sidewalk links. Imported OSM/KMC junction geometry; short inferred joining paths only.
// Native actual road/sidewalk mesh buffers decide whether a proposed gap exists and is safe.
using System;
using System.Collections.Generic;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        private sealed class R10WalkJoin
        {
            public readonly Vector2Int cell;
            public readonly float width;
            public readonly int type; // 0 ordinary corner, 1 crossing approach, 2 road fillet
            public readonly Vector2 proof;
            public readonly Vector2[] path;
            public R10WalkJoin(int x,int z,float w,int t,float px,float pz,params Vector2[] v)
            { cell=new(x,z);width=w;type=t;proof=new(px,pz);path=v; }
        }
        private static readonly R10WalkJoin[] route10WalkJoins = {
            new(-3,-4,1.3f,2,-2455.8f,-3392.1f,new Vector2(-2456.943f,-3395.148f),new Vector2(-2456.739f,-3394.637f),new Vector2(-2456.534f,-3394.234f),new Vector2(-2456.263f,-3393.872f),new Vector2(-2455.932f,-3393.563f),new Vector2(-2455.553f,-3393.317f),new Vector2(-2455.136f,-3393.14f),new Vector2(-2454.695f,-3393.039f),new Vector2(-2454.243f,-3393.016f),new Vector2(-2453.795f,-3393.072f),new Vector2(-2453.362f,-3393.206f),new Vector2(-2452.853f,-3393.414f)),
            new(-3,-5,1.3f,2,-2754.6f,-4776.6f,new Vector2(-2755.657f,-4780.831f),new Vector2(-2755.528f,-4780.296f),new Vector2(-2755.391f,-4779.835f),new Vector2(-2755.208f,-4779.39f),new Vector2(-2754.98f,-4778.966f),new Vector2(-2754.711f,-4778.567f),new Vector2(-2754.403f,-4778.198f),new Vector2(-2754.059f,-4777.862f),new Vector2(-2753.682f,-4777.563f),new Vector2(-2753.277f,-4777.303f),new Vector2(-2752.848f,-4777.086f),new Vector2(-2752.399f,-4776.914f),new Vector2(-2751.934f,-4776.788f),new Vector2(-2751.46f,-4776.71f),new Vector2(-2750.979f,-4776.68f),new Vector2(-2750.429f,-4776.675f)),
            new(-3,-5,1.3f,2,-2179.5f,-4767.3f,new Vector2(-2182.817f,-4767.596f),new Vector2(-2182.267f,-4767.584f),new Vector2(-2181.851f,-4767.609f),new Vector2(-2181.444f,-4767.7f),new Vector2(-2181.057f,-4767.856f),new Vector2(-2180.701f,-4768.072f),new Vector2(-2180.383f,-4768.342f),new Vector2(-2180.113f,-4768.66f),new Vector2(-2179.898f,-4769.017f),new Vector2(-2179.743f,-4769.404f),new Vector2(-2179.652f,-4769.811f),new Vector2(-2179.628f,-4770.227f),new Vector2(-2179.64f,-4770.777f)),
            new(-3,-5,1.3f,2,-2172.9f,-4767.6f,new Vector2(-2172.591f,-4770.446f),new Vector2(-2172.578f,-4769.897f),new Vector2(-2172.531f,-4769.459f),new Vector2(-2172.41f,-4769.035f),new Vector2(-2172.219f,-4768.639f),new Vector2(-2171.963f,-4768.28f),new Vector2(-2171.65f,-4767.97f),new Vector2(-2171.289f,-4767.718f),new Vector2(-2170.891f,-4767.531f),new Vector2(-2170.466f,-4767.414f),new Vector2(-2170.028f,-4767.37f),new Vector2(-2169.478f,-4767.363f)),
            new(-3,-5,1.3f,2,-2328.3f,-4770.3f,new Vector2(-2331.577f,-4770.45f),new Vector2(-2331.027f,-4770.442f),new Vector2(-2330.573f,-4770.474f),new Vector2(-2330.13f,-4770.587f),new Vector2(-2329.715f,-4770.775f),new Vector2(-2329.339f,-4771.033f),new Vector2(-2329.015f,-4771.354f),new Vector2(-2328.751f,-4771.726f),new Vector2(-2328.558f,-4772.139f),new Vector2(-2328.44f,-4772.58f),new Vector2(-2328.401f,-4773.034f),new Vector2(-2328.402f,-4773.584f)),
            new(-3,-5,1.3f,2,-2321.4f,-4770.0f,new Vector2(-2321.362f,-4773.37f),new Vector2(-2321.36f,-4772.82f),new Vector2(-2321.32f,-4772.377f),new Vector2(-2321.205f,-4771.947f),new Vector2(-2321.018f,-4771.543f),new Vector2(-2320.765f,-4771.178f),new Vector2(-2320.452f,-4770.861f),new Vector2(-2320.09f,-4770.602f),new Vector2(-2319.688f,-4770.41f),new Vector2(-2319.26f,-4770.289f),new Vector2(-2318.817f,-4770.243f),new Vector2(-2318.267f,-4770.235f)),
            new(-2,-4,1.3f,2,-1949.4f,-3421.5f,new Vector2(-1946.302f,-3423.204f),new Vector2(-1946.768f,-3422.912f),new Vector2(-1947.132f,-3422.651f),new Vector2(-1947.459f,-3422.346f),new Vector2(-1947.745f,-3422.001f),new Vector2(-1947.984f,-3421.623f),new Vector2(-1948.173f,-3421.217f),new Vector2(-1948.309f,-3420.79f),new Vector2(-1948.389f,-3420.35f),new Vector2(-1948.412f,-3419.903f),new Vector2(-1948.378f,-3419.456f),new Vector2(-1948.287f,-3419.018f),new Vector2(-1948.141f,-3418.595f),new Vector2(-1947.929f,-3418.087f)),
            new(-2,-5,1.3f,2,-1960.5f,-4281.0f,new Vector2(-1960.138f,-4284.287f),new Vector2(-1960.151f,-4283.737f),new Vector2(-1960.122f,-4283.286f),new Vector2(-1960.015f,-4282.846f),new Vector2(-1959.833f,-4282.432f),new Vector2(-1959.581f,-4282.056f),new Vector2(-1959.268f,-4281.73f),new Vector2(-1958.903f,-4281.463f),new Vector2(-1958.497f,-4281.264f),new Vector2(-1958.062f,-4281.139f),new Vector2(-1957.612f,-4281.091f),new Vector2(-1957.062f,-4281.082f)),
            new(-2,-5,1.3f,2,-1960.5f,-4274.4f,new Vector2(-1957.24f,-4274.044f),new Vector2(-1957.79f,-4274.053f),new Vector2(-1958.239f,-4274.022f),new Vector2(-1958.676f,-4273.914f),new Vector2(-1959.087f,-4273.731f),new Vector2(-1959.46f,-4273.48f),new Vector2(-1959.784f,-4273.168f),new Vector2(-1960.049f,-4272.805f),new Vector2(-1960.247f,-4272.401f),new Vector2(-1960.372f,-4271.969f),new Vector2(-1960.42f,-4271.521f),new Vector2(-1960.432f,-4270.972f)),
            new(-2,-5,1.3f,2,-1958.1f,-4377.3f,new Vector2(-1957.92f,-4380.707f),new Vector2(-1957.928f,-4380.157f),new Vector2(-1957.895f,-4379.704f),new Vector2(-1957.783f,-4379.264f),new Vector2(-1957.595f,-4378.851f),new Vector2(-1957.339f,-4378.476f),new Vector2(-1957.02f,-4378.152f),new Vector2(-1956.65f,-4377.889f),new Vector2(-1956.239f,-4377.695f),new Vector2(-1955.801f,-4377.575f),new Vector2(-1955.349f,-4377.534f),new Vector2(-1954.799f,-4377.533f)),
            new(-2,-5,1.3f,2,-1958.4f,-4370.7f,new Vector2(-1955.021f,-4370.493f),new Vector2(-1955.571f,-4370.495f),new Vector2(-1956.014f,-4370.457f),new Vector2(-1956.444f,-4370.345f),new Vector2(-1956.848f,-4370.16f),new Vector2(-1957.215f,-4369.909f),new Vector2(-1957.533f,-4369.599f),new Vector2(-1957.794f,-4369.239f),new Vector2(-1957.989f,-4368.839f),new Vector2(-1958.112f,-4368.412f),new Vector2(-1958.161f,-4367.971f),new Vector2(-1958.174f,-4367.421f)),
            new(-2,-4,1.3f,2,-1996.8f,-3563.4f,new Vector2(-1996.598f,-3558.906f),new Vector2(-1996.596f,-3559.456f),new Vector2(-1996.627f,-3559.928f),new Vector2(-1996.722f,-3560.393f),new Vector2(-1996.878f,-3560.84f),new Vector2(-1997.094f,-3561.262f),new Vector2(-1997.364f,-3561.651f),new Vector2(-1997.684f,-3562.0f),new Vector2(-1998.049f,-3562.302f),new Vector2(-1998.451f,-3562.553f),new Vector2(-1998.883f,-3562.746f),new Vector2(-1999.337f,-3562.88f),new Vector2(-1999.806f,-3562.951f),new Vector2(-2000.279f,-3562.959f),new Vector2(-2000.75f,-3562.902f),new Vector2(-2001.29f,-3562.799f)),
            new(-2,-4,1.3f,2,-1996.2f,-3572.4f,new Vector2(-1999.798f,-3571.776f),new Vector2(-1999.257f,-3571.878f),new Vector2(-1998.798f,-3571.998f),new Vector2(-1998.359f,-3572.179f),new Vector2(-1997.949f,-3572.418f),new Vector2(-1997.575f,-3572.71f),new Vector2(-1997.244f,-3573.05f),new Vector2(-1996.962f,-3573.431f),new Vector2(-1996.734f,-3573.848f),new Vector2(-1996.564f,-3574.291f),new Vector2(-1996.456f,-3574.753f),new Vector2(-1996.412f,-3575.226f),new Vector2(-1996.397f,-3575.776f)),
            new(-3,-5,1.3f,2,-2133.9f,-4739.4f,new Vector2(-2130.728f,-4739.228f),new Vector2(-2131.278f,-4739.236f),new Vector2(-2131.712f,-4739.207f),new Vector2(-2132.136f,-4739.104f),new Vector2(-2132.536f,-4738.932f),new Vector2(-2132.901f,-4738.695f),new Vector2(-2133.222f,-4738.401f),new Vector2(-2133.489f,-4738.056f),new Vector2(-2133.694f,-4737.672f),new Vector2(-2133.831f,-4737.258f),new Vector2(-2133.897f,-4736.828f),new Vector2(-2133.935f,-4736.279f)),
            new(-3,-5,1.3f,2,-2140.5f,-4739.4f,new Vector2(-2141.002f,-4736.125f),new Vector2(-2140.964f,-4736.673f),new Vector2(-2140.97f,-4737.092f),new Vector2(-2141.043f,-4737.505f),new Vector2(-2141.182f,-4737.9f),new Vector2(-2141.382f,-4738.268f),new Vector2(-2141.64f,-4738.598f),new Vector2(-2141.947f,-4738.883f),new Vector2(-2142.297f,-4739.114f),new Vector2(-2142.679f,-4739.286f),new Vector2(-2143.084f,-4739.393f),new Vector2(-2143.501f,-4739.434f),new Vector2(-2144.051f,-4739.443f)),
            new(-3,-5,1.3f,2,-2321.4f,-4742.7f,new Vector2(-2318.243f,-4742.302f),new Vector2(-2318.793f,-4742.311f),new Vector2(-2319.24f,-4742.28f),new Vector2(-2319.674f,-4742.172f),new Vector2(-2320.084f,-4741.99f),new Vector2(-2320.456f,-4741.741f),new Vector2(-2320.779f,-4741.431f),new Vector2(-2321.044f,-4741.07f),new Vector2(-2321.243f,-4740.669f),new Vector2(-2321.369f,-4740.24f),new Vector2(-2321.42f,-4739.795f),new Vector2(-2321.434f,-4739.245f)),
            new(-3,-5,1.3f,2,-2328.3f,-4742.7f,new Vector2(-2328.476f,-4739.289f),new Vector2(-2328.461f,-4739.839f),new Vector2(-2328.489f,-4740.292f),new Vector2(-2328.596f,-4740.734f),new Vector2(-2328.779f,-4741.15f),new Vector2(-2329.031f,-4741.527f),new Vector2(-2329.346f,-4741.855f),new Vector2(-2329.713f,-4742.122f),new Vector2(-2330.122f,-4742.321f),new Vector2(-2330.559f,-4742.446f),new Vector2(-2331.011f,-4742.492f),new Vector2(-2331.561f,-4742.499f)),
            new(-2,-5,1.3f,2,-1955.1f,-4745.7f,new Vector2(-1956.345f,-4747.966f),new Vector2(-1956.003f,-4747.535f),new Vector2(-1955.711f,-4747.211f),new Vector2(-1955.381f,-4746.926f),new Vector2(-1955.018f,-4746.684f),new Vector2(-1954.627f,-4746.489f),new Vector2(-1954.216f,-4746.344f),new Vector2(-1953.789f,-4746.251f),new Vector2(-1953.355f,-4746.212f),new Vector2(-1952.805f,-4746.198f)),
            new(-3,-5,1.3f,2,-2493.9f,-4744.8f,new Vector2(-2489.776f,-4744.707f),new Vector2(-2490.326f,-4744.724f),new Vector2(-2490.789f,-4744.708f),new Vector2(-2491.245f,-4744.631f),new Vector2(-2491.688f,-4744.494f),new Vector2(-2492.108f,-4744.3f),new Vector2(-2492.499f,-4744.053f),new Vector2(-2492.854f,-4743.755f),new Vector2(-2493.167f,-4743.414f),new Vector2(-2493.432f,-4743.034f),new Vector2(-2493.644f,-4742.622f),new Vector2(-2493.801f,-4742.186f),new Vector2(-2493.898f,-4741.734f),new Vector2(-2493.935f,-4741.272f),new Vector2(-2493.942f,-4740.722f)),
            new(-2,-4,1.3f,2,-1989.6f,-4031.7f,new Vector2(-1992.865f,-4030.673f),new Vector2(-1992.351f,-4030.87f),new Vector2(-1991.906f,-4031.077f),new Vector2(-1991.494f,-4031.345f),new Vector2(-1991.124f,-4031.667f),new Vector2(-1990.803f,-4032.038f),new Vector2(-1990.537f,-4032.451f),new Vector2(-1990.331f,-4032.897f),new Vector2(-1990.189f,-4033.367f),new Vector2(-1990.115f,-4033.852f),new Vector2(-1990.109f,-4034.343f),new Vector2(-1990.141f,-4034.892f)),
            new(-2,-5,1.3f,2,-1985.1f,-4380.0f,new Vector2(-1988.286f,-4380.29f),new Vector2(-1987.736f,-4380.269f),new Vector2(-1987.29f,-4380.29f),new Vector2(-1986.855f,-4380.388f),new Vector2(-1986.442f,-4380.559f),new Vector2(-1986.066f,-4380.799f),new Vector2(-1985.736f,-4381.1f),new Vector2(-1985.463f,-4381.453f),new Vector2(-1985.254f,-4381.848f),new Vector2(-1985.117f,-4382.273f),new Vector2(-1985.055f,-4382.716f),new Vector2(-1985.026f,-4383.265f)),
            new(-3,-5,1.3f,2,-2619.0f,-4746.6f,new Vector2(-2615.531f,-4746.508f),new Vector2(-2616.081f,-4746.516f),new Vector2(-2616.53f,-4746.482f),new Vector2(-2616.967f,-4746.371f),new Vector2(-2617.378f,-4746.186f),new Vector2(-2617.75f,-4745.932f),new Vector2(-2618.073f,-4745.618f),new Vector2(-2618.336f,-4745.252f),new Vector2(-2618.532f,-4744.846f),new Vector2(-2618.654f,-4744.412f),new Vector2(-2618.699f,-4743.964f),new Vector2(-2618.706f,-4743.414f)),
            new(-3,-5,1.3f,2,-2625.6f,-4746.9f,new Vector2(-2625.746f,-4743.507f),new Vector2(-2625.739f,-4744.057f),new Vector2(-2625.772f,-4744.506f),new Vector2(-2625.883f,-4744.943f),new Vector2(-2626.068f,-4745.353f),new Vector2(-2626.322f,-4745.726f),new Vector2(-2626.636f,-4746.048f),new Vector2(-2627.002f,-4746.312f),new Vector2(-2627.408f,-4746.507f),new Vector2(-2627.842f,-4746.629f),new Vector2(-2628.29f,-4746.674f),new Vector2(-2628.84f,-4746.682f)),
            new(-2,-5,1.3f,2,-1966.2f,-4764.3f,new Vector2(-1966.018f,-4768.527f),new Vector2(-1966.044f,-4767.977f),new Vector2(-1966.034f,-4767.512f),new Vector2(-1965.963f,-4767.052f),new Vector2(-1965.832f,-4766.606f),new Vector2(-1965.642f,-4766.181f),new Vector2(-1965.398f,-4765.784f),new Vector2(-1965.103f,-4765.424f),new Vector2(-1964.763f,-4765.106f),new Vector2(-1964.384f,-4764.836f),new Vector2(-1963.972f,-4764.619f),new Vector2(-1963.536f,-4764.458f),new Vector2(-1963.081f,-4764.356f),new Vector2(-1962.618f,-4764.316f),new Vector2(-1962.068f,-4764.305f)),
            new(-2,-4,1.3f,2,-1937.1f,-3428.1f,new Vector2(-1934.462f,-3429.89f),new Vector2(-1934.879f,-3429.532f),new Vector2(-1935.22f,-3429.196f),new Vector2(-1935.511f,-3428.818f),new Vector2(-1935.749f,-3428.403f),new Vector2(-1935.927f,-3427.96f),new Vector2(-1936.044f,-3427.497f),new Vector2(-1936.096f,-3427.022f),new Vector2(-1936.083f,-3426.544f),new Vector2(-1936.006f,-3426.073f),new Vector2(-1935.864f,-3425.616f),new Vector2(-1935.666f,-3425.103f)),
            new(-3,-4,1.3f,2,-2399.4f,-3248.1f,new Vector2(-2400.376f,-3251.276f),new Vector2(-2400.175f,-3250.765f),new Vector2(-2399.97f,-3250.353f),new Vector2(-2399.694f,-3249.984f),new Vector2(-2399.357f,-3249.67f),new Vector2(-2398.97f,-3249.42f),new Vector2(-2398.545f,-3249.243f),new Vector2(-2398.095f,-3249.145f),new Vector2(-2397.635f,-3249.128f),new Vector2(-2397.179f,-3249.192f),new Vector2(-2396.742f,-3249.337f),new Vector2(-2396.238f,-3249.556f)),
            new(-3,-4,1.3f,2,-2396.7f,-3241.8f,new Vector2(-2393.637f,-3243.01f),new Vector2(-2394.142f,-3242.791f),new Vector2(-2394.538f,-3242.577f),new Vector2(-2394.891f,-3242.297f),new Vector2(-2395.191f,-3241.96f),new Vector2(-2395.427f,-3241.576f),new Vector2(-2395.592f,-3241.157f),new Vector2(-2395.683f,-3240.716f),new Vector2(-2395.695f,-3240.265f),new Vector2(-2395.629f,-3239.819f),new Vector2(-2395.487f,-3239.392f),new Vector2(-2395.268f,-3238.887f)),
            new(0,3,1.3f,2,154.8f,3821.4f,new Vector2(158.456f,3820.309f),new Vector2(157.928f,3820.463f),new Vector2(157.535f,3820.613f),new Vector2(157.172f,3820.825f),new Vector2(156.848f,3821.093f),new Vector2(156.571f,3821.41f),new Vector2(156.35f,3821.768f),new Vector2(156.19f,3822.156f),new Vector2(156.095f,3822.566f),new Vector2(156.067f,3822.986f),new Vector2(156.108f,3823.404f),new Vector2(156.216f,3823.81f),new Vector2(156.389f,3824.194f),new Vector2(156.655f,3824.675f)),
            new(0,3,1.3f,2,148.2f,3823.2f,new Vector2(149.214f,3825.764f),new Vector2(148.948f,3825.283f),new Vector2(148.702f,3824.915f),new Vector2(148.397f,3824.595f),new Vector2(148.042f,3824.332f),new Vector2(147.647f,3824.133f),new Vector2(147.224f,3824.004f),new Vector2(146.785f,3823.949f),new Vector2(146.344f,3823.97f),new Vector2(145.912f,3824.065f),new Vector2(145.387f,3824.23f)),
            new(0,3,1.3f,2,570.0f,3682.8f,new Vector2(569.168f,3679.848f),new Vector2(569.374f,3680.358f),new Vector2(569.567f,3680.742f),new Vector2(569.821f,3681.088f),new Vector2(570.129f,3681.388f),new Vector2(570.483f,3681.632f),new Vector2(570.872f,3681.815f),new Vector2(571.285f,3681.93f),new Vector2(571.712f,3681.976f),new Vector2(572.141f,3681.95f),new Vector2(572.56f,3681.853f),new Vector2(573.084f,3681.686f)),
            new(0,3,1.3f,2,297.0f,3766.8f,new Vector2(296.144f,3763.778f),new Vector2(296.339f,3764.292f),new Vector2(296.525f,3764.683f),new Vector2(296.775f,3765.038f),new Vector2(297.081f,3765.345f),new Vector2(297.433f,3765.598f),new Vector2(297.823f,3765.788f),new Vector2(298.239f,3765.91f),new Vector2(298.67f,3765.96f),new Vector2(299.103f,3765.938f),new Vector2(299.526f,3765.844f),new Vector2(300.051f,3765.681f)),
            new(0,3,1.3f,2,290.7f,3768.6f,new Vector2(287.325f,3769.652f),new Vector2(287.85f,3769.489f),new Vector2(288.241f,3769.331f),new Vector2(288.6f,3769.112f),new Vector2(288.919f,3768.837f),new Vector2(289.19f,3768.515f),new Vector2(289.404f,3768.153f),new Vector2(289.557f,3767.761f),new Vector2(289.644f,3767.349f),new Vector2(289.663f,3766.928f),new Vector2(289.614f,3766.51f),new Vector2(289.498f,3766.106f),new Vector2(289.303f,3765.591f)),
            new(0,3,1.3f,2,602.4f,3672.3f,new Vector2(602.08f,3668.623f),new Vector2(602.13f,3669.17f),new Vector2(602.212f,3669.622f),new Vector2(602.372f,3670.053f),new Vector2(602.607f,3670.448f),new Vector2(602.907f,3670.795f),new Vector2(603.264f,3671.084f),new Vector2(603.667f,3671.305f),new Vector2(604.102f,3671.451f),new Vector2(604.556f,3671.518f),new Vector2(605.015f,3671.504f),new Vector2(605.464f,3671.408f),new Vector2(605.99f,3671.246f)),
            new(0,3,1.3f,2,595.8f,3674.7f,new Vector2(593.047f,3675.29f),new Vector2(593.57f,3675.122f),new Vector2(593.973f,3674.955f),new Vector2(594.342f,3674.722f),new Vector2(594.666f,3674.43f),new Vector2(594.937f,3674.088f),new Vector2(595.146f,3673.706f),new Vector2(595.288f,3673.294f),new Vector2(595.359f,3672.863f),new Vector2(595.356f,3672.427f),new Vector2(595.307f,3671.88f)),
            new(0,3,1.3f,2,469.5f,3713.4f,new Vector2(468.882f,3709.931f),new Vector2(469.014f,3710.465f),new Vector2(469.147f,3710.862f),new Vector2(469.343f,3711.233f),new Vector2(469.596f,3711.567f),new Vector2(469.899f,3711.856f),new Vector2(470.245f,3712.092f),new Vector2(470.625f,3712.269f),new Vector2(471.029f,3712.382f),new Vector2(471.445f,3712.429f),new Vector2(471.864f,3712.408f),new Vector2(472.273f,3712.319f),new Vector2(472.8f,3712.16f)),
            new(0,3,1.3f,2,463.2f,3715.2f,new Vector2(460.061f,3716.043f),new Vector2(460.587f,3715.882f),new Vector2(460.99f,3715.72f),new Vector2(461.36f,3715.492f),new Vector2(461.687f,3715.206f),new Vector2(461.962f,3714.869f),new Vector2(462.176f,3714.491f),new Vector2(462.324f,3714.083f),new Vector2(462.401f,3713.655f),new Vector2(462.406f,3713.22f),new Vector2(462.337f,3712.791f),new Vector2(462.205f,3712.257f)),
            new(0,3,1.3f,2,401.1f,3734.4f,new Vector2(400.048f,3731.754f),new Vector2(400.312f,3732.237f),new Vector2(400.556f,3732.605f),new Vector2(400.859f,3732.926f),new Vector2(401.213f,3733.191f),new Vector2(401.606f,3733.392f),new Vector2(402.028f,3733.523f),new Vector2(402.466f,3733.581f),new Vector2(402.908f,3733.562f),new Vector2(403.34f,3733.469f),new Vector2(403.865f,3733.308f)),
            new(0,3,1.3f,2,394.5f,3736.2f,new Vector2(390.929f,3737.32f),new Vector2(391.454f,3737.156f),new Vector2(391.876f,3736.982f),new Vector2(392.261f,3736.737f),new Vector2(392.597f,3736.427f),new Vector2(392.873f,3736.064f),new Vector2(393.08f,3735.657f),new Vector2(393.214f,3735.221f),new Vector2(393.268f,3734.768f),new Vector2(393.241f,3734.312f),new Vector2(393.135f,3733.868f),new Vector2(392.953f,3733.45f),new Vector2(392.689f,3732.967f)),
            new(0,3,1.3f,2,769.2f,3620.4f,new Vector2(768.294f,3617.336f),new Vector2(768.489f,3617.851f),new Vector2(768.677f,3618.243f),new Vector2(768.929f,3618.599f),new Vector2(769.236f,3618.907f),new Vector2(769.591f,3619.159f),new Vector2(769.983f,3619.348f),new Vector2(770.401f,3619.469f),new Vector2(770.834f,3619.518f),new Vector2(771.269f,3619.493f),new Vector2(771.693f,3619.396f),new Vector2(772.217f,3619.229f)),
            new(0,3,1.3f,2,762.6f,3622.5f,new Vector2(759.492f,3623.25f),new Vector2(760.017f,3623.086f),new Vector2(760.407f,3622.928f),new Vector2(760.767f,3622.709f),new Vector2(761.085f,3622.434f),new Vector2(761.356f,3622.111f),new Vector2(761.57f,3621.749f),new Vector2(761.723f,3621.357f),new Vector2(761.809f,3620.945f),new Vector2(761.828f,3620.524f),new Vector2(761.779f,3620.106f),new Vector2(761.662f,3619.702f),new Vector2(761.467f,3619.188f)),
            new(0,3,1.3f,2,901.2f,3588.6f,new Vector2(905.751f,3586.972f),new Vector2(905.229f,3587.145f),new Vector2(904.784f,3587.32f),new Vector2(904.361f,3587.542f),new Vector2(903.965f,3587.809f),new Vector2(903.599f,3588.118f),new Vector2(903.27f,3588.464f),new Vector2(902.98f,3588.844f),new Vector2(902.734f,3589.254f),new Vector2(902.533f,3589.688f),new Vector2(902.381f,3590.141f),new Vector2(902.279f,3590.608f),new Vector2(902.228f,3591.083f),new Vector2(902.23f,3591.561f),new Vector2(902.283f,3592.036f),new Vector2(902.388f,3592.502f),new Vector2(902.543f,3592.954f),new Vector2(902.749f,3593.464f)),
            new(0,3,1.3f,2,886.5f,3582.6f,new Vector2(882.133f,3584.103f),new Vector2(882.657f,3583.936f),new Vector2(883.11f,3583.761f),new Vector2(883.539f,3583.533f),new Vector2(883.939f,3583.257f),new Vector2(884.303f,3582.936f),new Vector2(884.627f,3582.574f),new Vector2(884.905f,3582.176f),new Vector2(885.135f,3581.748f),new Vector2(885.313f,3581.296f),new Vector2(885.436f,3580.826f),new Vector2(885.503f,3580.345f),new Vector2(885.512f,3579.859f),new Vector2(885.465f,3579.376f),new Vector2(885.36f,3578.901f),new Vector2(885.2f,3578.443f),new Vector2(884.989f,3577.935f)),
            new(-3,-5,1.3f,2,-2777.4f,-4300.8f,new Vector2(-2777.367f,-4304.827f),new Vector2(-2777.375f,-4304.277f),new Vector2(-2777.351f,-4303.823f),new Vector2(-2777.269f,-4303.376f),new Vector2(-2777.13f,-4302.943f),new Vector2(-2776.936f,-4302.532f),new Vector2(-2776.69f,-4302.149f),new Vector2(-2776.397f,-4301.802f),new Vector2(-2776.061f,-4301.496f),new Vector2(-2775.688f,-4301.235f),new Vector2(-2775.285f,-4301.026f),new Vector2(-2774.858f,-4300.87f),new Vector2(-2774.414f,-4300.771f),new Vector2(-2773.961f,-4300.73f),new Vector2(-2773.411f,-4300.716f)),
            new(-2,-1,1.3f,2,-1048.8f,-140.4f,new Vector2(-1048.597f,-137.488f),new Vector2(-1048.725f,-138.023f),new Vector2(-1048.863f,-138.481f),new Vector2(-1049.054f,-138.919f),new Vector2(-1049.294f,-139.333f),new Vector2(-1049.581f,-139.715f),new Vector2(-1049.91f,-140.062f),new Vector2(-1050.278f,-140.368f),new Vector2(-1050.678f,-140.63f),new Vector2(-1051.106f,-140.843f),new Vector2(-1051.612f,-141.059f)),
            new(-3,-4,1.3f,2,-2508.3f,-3521.7f,new Vector2(-2509.369f,-3524.855f),new Vector2(-2509.165f,-3524.344f),new Vector2(-2508.963f,-3523.944f),new Vector2(-2508.695f,-3523.585f),new Vector2(-2508.37f,-3523.277f),new Vector2(-2507.996f,-3523.031f),new Vector2(-2507.586f,-3522.852f),new Vector2(-2507.15f,-3522.747f),new Vector2(-2506.703f,-3522.719f),new Vector2(-2506.258f,-3522.768f),new Vector2(-2505.828f,-3522.893f),new Vector2(-2505.316f,-3523.092f)),
            new(-3,-4,1.3f,2,-2505.9f,-3515.4f,new Vector2(-2502.632f,-3516.582f),new Vector2(-2503.145f,-3516.383f),new Vector2(-2503.553f,-3516.182f),new Vector2(-2503.919f,-3515.913f),new Vector2(-2504.232f,-3515.583f),new Vector2(-2504.483f,-3515.204f),new Vector2(-2504.663f,-3514.787f),new Vector2(-2504.768f,-3514.344f),new Vector2(-2504.793f,-3513.89f),new Vector2(-2504.739f,-3513.439f),new Vector2(-2504.606f,-3513.004f),new Vector2(-2504.4f,-3512.494f)),
            new(-3,-4,1.3f,2,-2339.1f,-3109.8f,new Vector2(-2341.335f,-3114.489f),new Vector2(-2341.113f,-3113.986f),new Vector2(-2340.89f,-3113.545f),new Vector2(-2340.622f,-3113.129f),new Vector2(-2340.313f,-3112.744f),new Vector2(-2339.964f,-3112.394f),new Vector2(-2339.581f,-3112.082f),new Vector2(-2339.167f,-3111.811f),new Vector2(-2338.727f,-3111.586f),new Vector2(-2338.266f,-3111.408f),new Vector2(-2337.789f,-3111.279f),new Vector2(-2337.301f,-3111.201f),new Vector2(-2336.807f,-3111.174f),new Vector2(-2336.314f,-3111.2f),new Vector2(-2335.825f,-3111.277f),new Vector2(-2335.348f,-3111.404f),new Vector2(-2334.886f,-3111.581f),new Vector2(-2334.384f,-3111.804f)),
            new(-3,-5,1.3f,2,-2773.5f,-4629.6f,new Vector2(-2772.89f,-4633.108f),new Vector2(-2772.951f,-4632.561f),new Vector2(-2772.961f,-4632.121f),new Vector2(-2772.897f,-4631.686f),new Vector2(-2772.76f,-4631.268f),new Vector2(-2772.554f,-4630.879f),new Vector2(-2772.286f,-4630.53f),new Vector2(-2771.962f,-4630.233f),new Vector2(-2771.592f,-4629.994f),new Vector2(-2771.187f,-4629.822f),new Vector2(-2770.759f,-4629.721f),new Vector2(-2770.32f,-4629.694f),new Vector2(-2769.77f,-4629.707f)),
            new(-3,-5,1.3f,2,-2773.8f,-4622.7f,new Vector2(-2770.558f,-4622.646f),new Vector2(-2771.108f,-4622.633f),new Vector2(-2771.553f,-4622.584f),new Vector2(-2771.983f,-4622.459f),new Vector2(-2772.384f,-4622.261f),new Vector2(-2772.746f,-4621.997f),new Vector2(-2773.056f,-4621.675f),new Vector2(-2773.307f,-4621.304f),new Vector2(-2773.489f,-4620.895f),new Vector2(-2773.599f,-4620.461f),new Vector2(-2773.631f,-4620.014f),new Vector2(-2773.624f,-4619.464f)),
            new(-3,-4,1.3f,2,-2611.5f,-3782.7f,new Vector2(-2613.638f,-3787.199f),new Vector2(-2613.427f,-3786.691f),new Vector2(-2613.214f,-3786.247f),new Vector2(-2612.956f,-3785.828f),new Vector2(-2612.656f,-3785.438f),new Vector2(-2612.317f,-3785.081f),new Vector2(-2611.943f,-3784.761f),new Vector2(-2611.537f,-3784.482f),new Vector2(-2611.105f,-3784.246f),new Vector2(-2610.651f,-3784.057f),new Vector2(-2610.179f,-3783.916f),new Vector2(-2609.696f,-3783.824f),new Vector2(-2609.205f,-3783.784f),new Vector2(-2608.713f,-3783.795f),new Vector2(-2608.224f,-3783.856f),new Vector2(-2607.745f,-3783.968f),new Vector2(-2607.28f,-3784.13f),new Vector2(-2606.771f,-3784.337f)),
            new(-3,-4,1.3f,2,-2604.0f,-3760.5f,new Vector2(-2599.414f,-3762.577f),new Vector2(-2599.923f,-3762.367f),new Vector2(-2600.366f,-3762.156f),new Vector2(-2600.785f,-3761.9f),new Vector2(-2601.175f,-3761.602f),new Vector2(-2601.533f,-3761.266f),new Vector2(-2601.853f,-3760.893f),new Vector2(-2602.133f,-3760.49f),new Vector2(-2602.369f,-3760.06f),new Vector2(-2602.56f,-3759.607f),new Vector2(-2602.702f,-3759.137f),new Vector2(-2602.795f,-3758.655f),new Vector2(-2602.837f,-3758.166f),new Vector2(-2602.828f,-3757.675f),new Vector2(-2602.769f,-3757.187f),new Vector2(-2602.659f,-3756.709f),new Vector2(-2602.499f,-3756.244f),new Vector2(-2602.294f,-3755.734f)),
            new(-2,-4,1.3f,2,-2031.3f,-3565.5f,new Vector2(-2032.455f,-3567.399f),new Vector2(-2032.044f,-3567.034f),new Vector2(-2031.684f,-3566.754f),new Vector2(-2031.29f,-3566.523f),new Vector2(-2030.869f,-3566.345f),new Vector2(-2030.429f,-3566.224f),new Vector2(-2029.977f,-3566.161f),new Vector2(-2029.52f,-3566.157f),new Vector2(-2029.067f,-3566.213f),new Vector2(-2028.527f,-3566.315f)),
            new(-2,-4,1.3f,2,-2023.8f,-3558.3f,new Vector2(-2019.759f,-3559.288f),new Vector2(-2020.3f,-3559.185f),new Vector2(-2020.731f,-3559.065f),new Vector2(-2021.136f,-3558.874f),new Vector2(-2021.503f,-3558.617f),new Vector2(-2021.822f,-3558.302f),new Vector2(-2022.083f,-3557.938f),new Vector2(-2022.28f,-3557.535f),new Vector2(-2022.406f,-3557.106f),new Vector2(-2022.457f,-3556.661f),new Vector2(-2022.433f,-3556.213f),new Vector2(-2022.335f,-3555.776f),new Vector2(-2022.164f,-3555.362f),new Vector2(-2021.926f,-3554.982f),new Vector2(-2021.595f,-3554.543f)),
            new(-3,-4,1.4f,0,0f,0f,new Vector2(-2358.858f,-3075.411f),new Vector2(-2358.036f,-3075.778f),new Vector2(-2357.924f,-3074.885f)),
            new(-2,-4,1.4f,0,0f,0f,new Vector2(-1963.101f,-4030.221f),new Vector2(-1963.947f,-4029.912f),new Vector2(-1963.91f,-4030.811f)),
            new(-3,-5,1.4f,0,0f,0f,new Vector2(-2493.358f,-4773.165f),new Vector2(-2494.258f,-4773.179f),new Vector2(-2494.358f,-4774.073f)),
            new(-3,-5,1.4f,0,0f,0f,new Vector2(-2502.825f,-4774.21f),new Vector2(-2502.726f,-4773.316f),new Vector2(-2503.625f,-4773.331f)),
            new(-3,-3,1.4f,0,0f,0f,new Vector2(-2204.935f,-2694.021f),new Vector2(-2204.1f,-2694.357f),new Vector2(-2203.809f,-2693.505f)),
            new(-3,-3,1.4f,0,0f,0f,new Vector2(-2280.471f,-2879.807f),new Vector2(-2280.132f,-2878.973f),new Vector2(-2280.962f,-2878.625f)),
            new(-3,-3,1.4f,0,0f,0f,new Vector2(-2278.346f,-2872.24f),new Vector2(-2277.516f,-2872.588f),new Vector2(-2277.173f,-2871.756f)),
            new(-2,-4,1.4f,0,0f,0f,new Vector2(-1989.545f,-4021.636f),new Vector2(-1989.502f,-4020.737f),new Vector2(-1990.344f,-4020.419f)),
            new(-2,-4,1.4f,0,0f,0f,new Vector2(-1990.198f,-4010.428f),new Vector2(-1989.356f,-4010.746f),new Vector2(-1989.359f,-4009.846f)),
            new(-2,-5,1.4f,0,0f,0f,new Vector2(-1952.012f,-4734.802f),new Vector2(-1951.996f,-4735.702f),new Vector2(-1951.096f,-4735.678f)),
            new(-2,-4,1.4f,0,0f,0f,new Vector2(-1940.362f,-3439.942f),new Vector2(-1941.045f,-3439.356f),new Vector2(-1941.368f,-3440.196f)),
            new(-3,-3,1.4f,0,0f,0f,new Vector2(-2168.267f,-2706.319f),new Vector2(-2168.592f,-2707.158f),new Vector2(-2167.763f,-2707.51f)),
            new(-3,-4,1.4f,0,0f,0f,new Vector2(-2332.673f,-3097.347f),new Vector2(-2333.507f,-3097.009f),new Vector2(-2333.87f,-3097.833f)),
            new(0,3,1.4f,0,0f,0f,new Vector2(897.595f,3578.645f),new Vector2(896.741f,3578.928f),new Vector2(896.396f,3578.097f)),
            new(0,3,1.4f,0,0f,0f,new Vector2(889.738f,3591.614f),new Vector2(890.595f,3591.34f),new Vector2(890.933f,3592.174f)),
            new(-3,-5,1.4f,0,0f,0f,new Vector2(-2777.451f,-4291.443f),new Vector2(-2777.437f,-4292.343f),new Vector2(-2776.537f,-4292.321f)),
            new(-3,-4,1.4f,0,0f,0f,new Vector2(-2334.518f,-3099.301f),new Vector2(-2334.881f,-3100.124f),new Vector2(-2334.058f,-3100.49f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2321.793f,-3078.448f),new Vector2(-2321.621f,-3078.575f),new Vector2(-2321.186f,-3078.898f)),
            new(1,3,1.0f,1,0f,0f,new Vector2(1049.206f,3532.527f),new Vector2(1049.156f,3532.365f),new Vector2(1049.037f,3531.977f)),
            new(1,3,1.0f,1,0f,0f,new Vector2(1051.918f,3541.37f),new Vector2(1051.967f,3541.531f),new Vector2(1052.086f,3541.92f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2355.001f,-3062.602f),new Vector2(-2355.163f,-3062.533f),new Vector2(-2355.521f,-3062.293f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2642.382f,-3758.94f),new Vector2(-2642.32f,-3758.783f),new Vector2(-2642.171f,-3758.405f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2645.793f,-3767.538f),new Vector2(-2645.855f,-3767.695f),new Vector2(-2646.005f,-3768.073f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2641.126f,-3756.498f),new Vector2(-2641.192f,-3756.661f),new Vector2(-2641.441f,-3757.016f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2637.667f,-3747.919f),new Vector2(-2637.604f,-3747.762f),new Vector2(-2637.452f,-3747.385f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2609.977f,-3744.101f),new Vector2(-2609.813f,-3744.169f),new Vector2(-2609.477f,-3744.456f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1989.727f,-4379.699f),new Vector2(-1989.724f,-4379.868f),new Vector2(-1989.719f,-4380.274f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1989.801f,-4373.949f),new Vector2(-1989.803f,-4373.781f),new Vector2(-1989.809f,-4373.374f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2134.965f,-4730.7f),new Vector2(-2134.796f,-4730.693f),new Vector2(-2134.39f,-4730.676f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2140.71f,-4730.943f),new Vector2(-2140.878f,-4730.95f),new Vector2(-2141.284f,-4730.967f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1981.369f,-4754.243f),new Vector2(-1981.372f,-4754.065f),new Vector2(-1981.524f,-4753.649f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1981.237f,-4764.242f),new Vector2(-1981.234f,-4764.431f),new Vector2(-1981.559f,-4764.828f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1937.914f,-4745.153f),new Vector2(-1937.914f,-4745.322f),new Vector2(-1937.912f,-4745.729f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1937.95f,-4735.904f),new Vector2(-1937.95f,-4735.735f),new Vector2(-1937.952f,-4735.329f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1982.158f,-4736.448f),new Vector2(-1982.17f,-4736.235f),new Vector2(-1982.198f,-4735.695f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1966.534f,-4771.296f),new Vector2(-1966.365f,-4771.288f),new Vector2(-1965.96f,-4771.269f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1973.776f,-4771.633f),new Vector2(-1973.945f,-4771.64f),new Vector2(-1974.351f,-4771.659f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1960.153f,-4728.118f),new Vector2(-1960.329f,-4728.121f),new Vector2(-1960.753f,-4728.055f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1952.904f,-4728.005f),new Vector2(-1952.728f,-4728.002f),new Vector2(-1952.304f,-4728.073f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1972.139f,-4728.013f),new Vector2(-1971.964f,-4728.013f),new Vector2(-1971.539f,-4728.029f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1979.389f,-4728.019f),new Vector2(-1979.564f,-4728.019f),new Vector2(-1979.987f,-4728.098f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2608.631f,-3744.971f),new Vector2(-2608.796f,-3744.905f),new Vector2(-2609.127f,-3744.608f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2600.049f,-3748.422f),new Vector2(-2599.88f,-3748.49f),new Vector2(-2599.588f,-3748.858f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2337.322f,-4769.896f),new Vector2(-2337.319f,-4770.075f),new Vector2(-2337.143f,-4770.489f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2338.264f,-4743.233f),new Vector2(-2338.267f,-4743.019f),new Vector2(-2338.274f,-4742.478f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2322.006f,-4773.266f),new Vector2(-2321.837f,-4773.266f),new Vector2(-2321.431f,-4773.267f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2327.756f,-4773.248f),new Vector2(-2327.925f,-4773.248f),new Vector2(-2328.331f,-4773.247f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2495.363f,-4777.612f),new Vector2(-2495.194f,-4777.608f),new Vector2(-2494.788f,-4777.6f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2502.612f,-4777.764f),new Vector2(-2502.78f,-4777.767f),new Vector2(-2503.186f,-4777.776f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2510.815f,-4745.781f),new Vector2(-2510.818f,-4745.611f),new Vector2(-2510.782f,-4745.199f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2494.679f,-4733.768f),new Vector2(-2494.51f,-4733.766f),new Vector2(-2494.104f,-4733.76f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2501.928f,-4733.864f),new Vector2(-2502.097f,-4733.866f),new Vector2(-2502.504f,-4733.872f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2482.842f,-4745.137f),new Vector2(-2482.845f,-4744.973f),new Vector2(-2482.724f,-4744.592f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2770.848f,-4788.839f),new Vector2(-2771.144f,-4788.792f),new Vector2(-2772.05f,-4790.317f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2758.753f,-4790.782f),new Vector2(-2758.586f,-4790.808f),new Vector2(-2758.185f,-4790.873f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2800.337f,-4782.466f),new Vector2(-2800.506f,-4782.471f),new Vector2(-2800.912f,-4782.485f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2765.833f,-4745.241f),new Vector2(-2766.003f,-4745.284f),new Vector2(-2766.401f,-4745.44f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2753.954f,-4742.25f),new Vector2(-2753.79f,-4742.209f),new Vector2(-2753.396f,-4742.109f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2788.296f,-4748.88f),new Vector2(-2788.11f,-4748.885f),new Vector2(-2787.7f,-4748.619f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2800.542f,-4748.587f),new Vector2(-2800.711f,-4748.583f),new Vector2(-2801.117f,-4748.573f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2788.302f,-4285.375f),new Vector2(-2788.477f,-4285.377f),new Vector2(-2788.901f,-4285.428f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2778.303f,-4285.22f),new Vector2(-2778.125f,-4285.217f),new Vector2(-2777.704f,-4285.36f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2789.641f,-4285.604f),new Vector2(-2789.461f,-4285.605f),new Vector2(-2789.044f,-4285.432f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2789.104f,-4308.281f),new Vector2(-2788.929f,-4308.277f),new Vector2(-2788.532f,-4308.479f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2787.961f,-4308.62f),new Vector2(-2788.132f,-4308.623f),new Vector2(-2788.532f,-4308.479f)),
            new(-3,-5,1.0f,1,0f,0f,new Vector2(-2777.962f,-4308.482f),new Vector2(-2777.785f,-4308.48f),new Vector2(-2777.363f,-4308.588f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2185.012f,-2719.78f),new Vector2(-2185.176f,-2719.716f),new Vector2(-2185.603f,-2719.647f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2175.686f,-2723.39f),new Vector2(-2175.487f,-2723.467f),new Vector2(-2174.982f,-2723.662f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2209.353f,-2710.62f),new Vector2(-2209.519f,-2710.556f),new Vector2(-2209.86f,-2710.275f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2190.217f,-2686.976f),new Vector2(-2190.05f,-2687.033f),new Vector2(-2189.689f,-2687.279f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2199.681f,-2683.746f),new Vector2(-2199.883f,-2683.677f),new Vector2(-2200.396f,-2683.502f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2174.585f,-2692.851f),new Vector2(-2174.748f,-2692.788f),new Vector2(-2175.152f,-2692.656f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2165.259f,-2696.462f),new Vector2(-2165.095f,-2696.526f),new Vector2(-2164.739f,-2696.775f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2168.32f,-2714.145f),new Vector2(-2168.386f,-2714.3f),new Vector2(-2168.545f,-2714.674f)),
            new(-3,-3,1.0f,1,0f,0f,new Vector2(-2166.072f,-2708.852f),new Vector2(-2166.006f,-2708.697f),new Vector2(-2165.847f,-2708.324f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1947.445f,-4371.122f),new Vector2(-1947.447f,-4370.953f),new Vector2(-1947.45f,-4370.547f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1947.389f,-4376.871f),new Vector2(-1947.388f,-4377.04f),new Vector2(-1947.384f,-4377.447f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1951.319f,-4280.335f),new Vector2(-1951.319f,-4280.504f),new Vector2(-1951.317f,-4280.91f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1951.343f,-4274.585f),new Vector2(-1951.343f,-4274.416f),new Vector2(-1951.345f,-4274.01f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1979.823f,-4258.004f),new Vector2(-1979.648f,-4258.0f),new Vector2(-1979.224f,-4257.965f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1987.071f,-4258.177f),new Vector2(-1987.246f,-4258.181f),new Vector2(-1987.671f,-4258.214f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1997.157f,-4017.235f),new Vector2(-1997.217f,-4017.393f),new Vector2(-1997.36f,-4017.773f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1994.246f,-4009.515f),new Vector2(-1994.186f,-4009.358f),new Vector2(-1994.043f,-4008.977f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1997.754f,-4019.275f),new Vector2(-1997.691f,-4019.111f),new Vector2(-1997.623f,-4018.684f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-2000.705f,-4026.979f),new Vector2(-2000.766f,-4027.137f),new Vector2(-2000.911f,-4027.516f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1988.615f,-4005.674f),new Vector2(-1988.829f,-4005.677f),new Vector2(-1989.37f,-4005.684f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1965.528f,-4009.919f),new Vector2(-1965.315f,-4009.911f),new Vector2(-1964.774f,-4009.888f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1952.171f,-4037.285f),new Vector2(-1952.056f,-4037.008f),new Vector2(-1951.143f,-4034.817f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1955.335f,-4044.904f),new Vector2(-1955.4f,-4045.059f),new Vector2(-1955.556f,-4045.434f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1955.421f,-4032.412f),new Vector2(-1955.486f,-4032.568f),new Vector2(-1955.642f,-4032.943f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1952.249f,-4024.796f),new Vector2(-1952.184f,-4024.641f),new Vector2(-1952.028f,-4024.265f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1971.017f,-4052.877f),new Vector2(-1971.317f,-4052.88f),new Vector2(-1972.841f,-4049.958f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1963.767f,-4052.799f),new Vector2(-1963.554f,-4052.797f),new Vector2(-1963.012f,-4052.791f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1982.953f,-4047.173f),new Vector2(-1982.653f,-4047.191f),new Vector2(-1981.83f,-4048.081f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1990.19f,-4046.749f),new Vector2(-1990.404f,-4046.737f),new Vector2(-1990.944f,-4046.705f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1990.689f,-3842.646f),new Vector2(-1990.864f,-3842.648f),new Vector2(-1991.288f,-3842.683f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1979.035f,-3597.687f),new Vector2(-1979.21f,-3597.689f),new Vector2(-1979.635f,-3597.63f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1971.785f,-3597.615f),new Vector2(-1971.61f,-3597.613f),new Vector2(-1971.185f,-3597.668f)),
            new(-2,-4,1.0f,1,0f,0f,new Vector2(-1995.184f,-3597.67f),new Vector2(-1995.361f,-3597.674f),new Vector2(-1995.784f,-3597.567f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2384.513f,-3253.928f),new Vector2(-2384.58f,-3254.083f),new Vector2(-2384.742f,-3254.456f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2382.229f,-3248.651f),new Vector2(-2382.162f,-3248.496f),new Vector2(-2382.001f,-3248.124f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2188.686f,-3317.579f),new Vector2(-2188.53f,-3317.642f),new Vector2(-2188.153f,-3317.795f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2194.017f,-3315.423f),new Vector2(-2194.173f,-3315.36f),new Vector2(-2194.549f,-3315.207f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(255.243f,595.08f),new Vector2(255.164f,594.93f),new Vector2(254.974f,594.571f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(257.932f,600.162f),new Vector2(258.01f,600.311f),new Vector2(258.2f,600.67f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(242.348f,568.884f),new Vector2(242.427f,569.033f),new Vector2(242.617f,569.393f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(239.665f,563.798f),new Vector2(239.587f,563.649f),new Vector2(239.397f,563.289f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1976.982f,-4385.884f),new Vector2(-1976.803f,-4385.875f),new Vector2(-1976.38f,-4386.033f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1984.222f,-4386.265f),new Vector2(-1984.4f,-4386.275f),new Vector2(-1984.823f,-4386.121f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1965.736f,-4385.94f),new Vector2(-1965.911f,-4385.942f),new Vector2(-1966.336f,-4385.929f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1958.487f,-4385.831f),new Vector2(-1958.312f,-4385.828f),new Vector2(-1957.887f,-4385.839f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1968.601f,-4257.596f),new Vector2(-1968.776f,-4257.6f),new Vector2(-1969.199f,-4257.656f)),
            new(-2,-5,1.0f,1,0f,0f,new Vector2(-1961.352f,-4257.449f),new Vector2(-1961.177f,-4257.445f),new Vector2(-1960.753f,-4257.409f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(38.052f,182.474f),new Vector2(37.989f,182.63f),new Vector2(37.836f,183.007f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(40.775f,175.755f),new Vector2(40.839f,175.599f),new Vector2(40.991f,175.222f)),
            new(-2,-2,1.0f,1,0f,0f,new Vector2(-1665.77f,-1608.214f),new Vector2(-1665.938f,-1608.224f),new Vector2(-1666.344f,-1608.249f)),
            new(-2,-1,1.0f,1,0f,0f,new Vector2(-1073.856f,-204.233f),new Vector2(-1074.022f,-204.176f),new Vector2(-1074.449f,-204.117f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(67.855f,243.373f),new Vector2(67.935f,243.521f),new Vector2(68.129f,243.879f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(63.456f,235.236f),new Vector2(63.375f,235.088f),new Vector2(63.182f,234.731f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(67.398f,245.627f),new Vector2(67.32f,245.477f),new Vector2(67.132f,245.117f)),
            new(0,0,1.0f,1,0f,0f,new Vector2(71.69f,253.821f),new Vector2(71.768f,253.97f),new Vector2(71.956f,254.331f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2375.271f,-3088.791f),new Vector2(-2375.335f,-3088.947f),new Vector2(-2375.489f,-3089.323f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2368.368f,-3072.266f),new Vector2(-2368.304f,-3072.11f),new Vector2(-2368.15f,-3071.735f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2354.243f,-3117.382f),new Vector2(-2354.408f,-3117.309f),new Vector2(-2354.862f,-3117.312f)),
            new(-3,-4,1.0f,1,0f,0f,new Vector2(-2345.093f,-3121.415f),new Vector2(-2344.932f,-3121.486f),new Vector2(-2344.489f,-3121.48f)),
            new(0,3,1.0f,1,0f,0f,new Vector2(558.08f,3687.012f),new Vector2(558.031f,3686.85f),new Vector2(557.913f,3686.462f)),
            new(0,3,1.0f,1,0f,0f,new Vector2(560.477f,3694.906f),new Vector2(560.526f,3695.067f),new Vector2(560.644f,3695.456f)),
            new(-1,3,1.0f,1,0f,0f,new Vector2(-87.387f,3918.903f),new Vector2(-87.534f,3918.82f),new Vector2(-87.887f,3918.62f)),
            new(-1,3,1.0f,1,0f,0f,new Vector2(-81.079f,3922.477f),new Vector2(-80.932f,3922.56f),new Vector2(-80.579f,3922.761f)),
            new(0,3,1.0f,1,0f,0f,new Vector2(907.211f,3576.062f),new Vector2(907.157f,3575.902f),new Vector2(907.03f,3575.517f)),
            new(0,3,1.0f,1,0f,0f,new Vector2(910.122f,3584.842f),new Vector2(910.175f,3585.002f),new Vector2(910.303f,3585.388f)),
        };
        // Map flat horizontal triangle coverage once per chunk, using the actual
        // edited/styled roads renderer output, not a second approximate road mesh.
        private sealed class R10WalkSurface
        {
            struct Tri { public Vector3 a,b,c; public Tri(Vector3 a,Vector3 b,Vector3 c){this.a=a;this.b=b;this.c=c;} }
            readonly Dictionary<Vector2Int,List<Tri>> grid=new();
            static Vector2Int K(float x,float z) => new(Mathf.FloorToInt(x/8f),Mathf.FloorToInt(z/8f));
            public R10WalkSurface(MeshBuffer mesh){Add(mesh);}
            public void Add(MeshBuffer mesh)
            {
                for(int i=0;i+2<mesh.Triangles.Count;i+=3)
                {
                    var a=mesh.Vertices[mesh.Triangles[i]]; var b=mesh.Vertices[mesh.Triangles[i+1]]; var c=mesh.Vertices[mesh.Triangles[i+2]];
                    var n=Vector3.Cross(b-a,c-a);
                    if(Mathf.Abs(n.y)<.001f || Mathf.Abs(n.y)<Mathf.Max(Mathf.Abs(n.x),Mathf.Abs(n.z)))continue;
                    if(Mathf.Min(a.y,b.y,c.y)>.45f || Mathf.Max(a.y,b.y,c.y)<-.05f)continue;
                    var lo=K(Mathf.Min(a.x,b.x,c.x),Mathf.Min(a.z,b.z,c.z));var hi=K(Mathf.Max(a.x,b.x,c.x),Mathf.Max(a.z,b.z,c.z));
                    var tr=new Tri(a,b,c);
                    for(int x=lo.x;x<=hi.x;x++)for(int z=lo.y;z<=hi.y;z++)
                    {
                        var k=new Vector2Int(x,z);
                        if(!grid.TryGetValue(k,out var l))grid[k]=l=new();
                        l.Add(tr);
                    }
                }
            }
            public bool Height(Vector2 p,out float h)
            {
                h=float.NegativeInfinity;
                if(!grid.TryGetValue(K(p.x,p.y),out var l))return false;
                foreach(var t in l)
                {
                    var a=t.a;var b=t.b;var c=t.c;
                    float xx=p.x-a.x,zz=p.y-a.z;
                    float dx1=b.x-a.x,dz1=b.z-a.z,dx2=c.x-a.x,dz2=c.z-a.z;
                    float det=dx1*dz2-dz1*dx2;
                    if(Mathf.Abs(det)<.00001f)continue;
                    float u=(xx*dz2-zz*dx2)/det,v=(dx1*zz-dz1*xx)/det;
                    if(u<-.0002f||v<-.0002f||u+v>1.0002f)continue;
                    float y=a.y+(b.y-a.y)*u+(c.y-a.y)*v;
                    if(y<.025f||y>.40f)continue;
                    h=Mathf.Max(h,y);
                }
                return h>float.NegativeInfinity;
            }
        }
        private static Vector2 R10W2(Vector3 p)=>new(p.x,p.z);
        // Native Strip uses mitered offset sections; tight curves can otherwise fold
        // the inside boundary over itself. The emitted quad must be convex, with
        // both edges progressing along each centreline segment. Validate the same
        // miter math as Strip before constructing render/collision triangles.
        private static bool R10WalkStripValid(IReadOnlyList<Vector2> p,float half)
        {
            float Cross(Vector2 a,Vector2 b)=>a.x*b.y-a.y*b.x;
            Vector2 Side(Vector2 a,Vector2 b){var v=(b-a).normalized;return new(-v.y,v.x);}
            var left=new Vector2[p.Count];var right=new Vector2[p.Count];
            for(int i=0;i<p.Count;i++)
            {
                var previous=Side(p[Mathf.Max(0,i-1)],p[i]);var next=Side(p[i],p[Mathf.Min(p.Count-1,i+1)]);
                var side=(previous+next).normalized;
                if(side.sqrMagnitude<.5f)return false;
                var edge=side*(half/Mathf.Max(.45f,Mathf.Max(Vector2.Dot(side,previous),Vector2.Dot(side,next))));
                left[i]=p[i]-edge;right[i]=p[i]+edge;
            }
            for(int i=1;i<p.Count;i++)
            {
                var dir=(p[i]-p[i-1]).normalized;
                if(Vector2.Dot(left[i]-left[i-1],dir)<.012f||Vector2.Dot(right[i]-right[i-1],dir)<.012f)return false;
                var a=left[i-1];var b=right[i-1];var c=right[i];var d=left[i];
                if(Cross(b-a,c-a)>=-.00002f||Cross(c-a,d-a)>=-.00002f||
                   Cross(c-b,d-b)>=-.00002f||Cross(d-c,a-c)>=-.00002f)return false;
            }
            // No non-neighbouring boundary edges may cross, either within the
            // turn or a narrow S-shaped return. A folded strip is never emitted.
            var ring=new List<Vector2>(left);for(int i=right.Length-1;i>=0;i--)ring.Add(right[i]);
            for(int i=0;i<ring.Count;i++)for(int j=i+2;j<ring.Count;j++)
            {
                int next=(i+1)%ring.Count,other=(j+1)%ring.Count;if(other==i)continue;
                var a=ring[i];var b=ring[next];var c=ring[j];var d=ring[other];
                if(Cross(b-a,c-a)*Cross(b-a,d-a)<0&&Cross(d-c,a-c)*Cross(d-c,b-c)<0)return false;
            }
            return true;
        }
        private void BuildRoute10WalkwayConnections(MeshBuffer walks,MeshBuffer streets,Material[] materials,PhysicsMaterial[] physics,bool collision)
        {
            var net=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if(!net||!net.HasRoute(10))return;
            bool any=false;foreach(var w in route10WalkJoins)if(w.cell==Cell){any=true;break;}
            if(!any)return;
            var pavement=new R10WalkSurface(streets);
            var sidewalk=new R10WalkSurface(walks);
            // Custom finishes are included in actual occupancy, but never changed.
            foreach(var pair in styled)
            {
                if(pair.Key.index==2)sidewalk.Add(pair.Value);
                else if(pair.Key.index==3)pavement.Add(pair.Value);
            }
            var result=new MeshBuffer();var origin=CityData.Origin(Cell);var origin2=R10W2(origin);
            foreach(var w in route10WalkJoins)
            {
                if(w.cell!=Cell || w.path.Length<2)continue;
                if(w.type==2&&!pavement.Height(w.proof-origin2,out _))continue;
                var ps=new List<Vector2>();foreach(var v in w.path)ps.Add(v-origin2);
                // Round a sharp corner modestly; authored fillets already follow their exact arc.
                if(w.type==0&&ps.Count==3)
                {
                    var a=ps[0];var b=ps[1];var c=ps[2];float extent=Mathf.Min(.4f,Mathf.Min(Vector2.Distance(a,b),Vector2.Distance(b,c))*.24f);
                    if(extent>.06f)
                    {
                        var m=b+(a-b).normalized*extent;var n=b+(c-b).normalized*extent;
                        var rounded=new List<Vector2>{a,m};
                        for(int k=1;k<5;k++){float t=k/5f;rounded.Add(Vector2.Lerp(Vector2.Lerp(m,b,t),Vector2.Lerp(b,n,t),t));}
                        rounded.Add(n);rounded.Add(c);
                        // A short 90-degree pedestrian corner needs an ordinary
                        // miter, not an impossible inside curve below half-width.
                        if(R10WalkStripValid(rounded,w.width/2))ps=rounded;
                    }
                }
                var head=ps[0];var tail=ps[^1];
                if(pavement.Height(head,out _)||pavement.Height(tail,out _))continue;
                if(!sidewalk.Height(tail,out float endY))continue;
                bool firstWalk=sidewalk.Height(head,out float startY);
                if(!firstWalk&&w.type!=1)continue;
                if(!firstWalk)
                {
                    // A zebra feeder is only allowed if its head really touches the asphalt edge.
                    var back=(head-ps[1]).normalized;bool roadNear=false;
                    for(float t=.10f;t<=.66f;t+=.10f)
                        if(pavement.Height(head+back*t,out float y)){startY=y;roadNear=true;break;}
                    if(!roadNear)continue;
                }
                // Independent check that this proposal actually repairs a gap.
                // Already joined sidewalks and fully paved crossing approaches remain untouched.
                bool missing=false;int missingCount=0;float length=0;
                for(int i=1;i<ps.Count;i++)
                {
                    float d=Vector2.Distance(ps[i-1],ps[i]);if(d<.001f)continue;
                    length+=d;
                    int count=Mathf.Max(1,Mathf.CeilToInt(d/.30f));var s=(ps[i]-ps[i-1]).normalized;var r=new Vector2(s.y,-s.x);
                    for(int j=0;j<=count;j++)
                    {
                        var p=Vector2.Lerp(ps[i-1],ps[i],(float)j/count);
                        foreach(float lat in new[]{-.30f,0f,.30f})
                        {
                            var q=p+r*(w.width*lat);
                            if(!sidewalk.Height(q,out _)&&!pavement.Height(q,out _)){missing=true;missingCount++;}
                        }
                    }
                }
                if(!missing||missingCount<2||length<.30f)continue;
                if(Mathf.Abs(startY-endY)>.20f||Mathf.Abs(startY-endY)>length*.16f)continue;
                var path=new Vector3[ps.Count];float at=0;
                for(int i=0;i<ps.Count;i++)
                {
                    if(i>0)at+=Vector2.Distance(ps[i-1],ps[i]);
                    path[i]=new Vector3(ps[i].x,Mathf.Lerp(startY,endY,at/length)+.003f,ps[i].y);
                }
                // Check the *rendered* strip (including its miter corners), not only the centreline.
                // If a neighbouring curb/road is tighter than expected, try a narrower walk and
                // otherwise skip rather than covering the asphalt or altering a protected path.
                MeshBuffer trial=null;
                for(float width=w.width;width>=.84f;width-=.12f)
                {
                    if(!R10WalkStripValid(ps,width/2))continue;
                    var b=new MeshBuffer();Strip(b,path,width/2,0);
                    bool clear=true;
                    for(int i=0;i+2<b.Triangles.Count&&clear;i+=3)
                    {
                        var a=b.Vertices[b.Triangles[i]];var bb=b.Vertices[b.Triangles[i+1]];var c=b.Vertices[b.Triangles[i+2]];
                        int N=Mathf.Max(2,Mathf.CeilToInt(Mathf.Max(Vector3.Distance(a,bb),Vector3.Distance(bb,c),Vector3.Distance(c,a))/.22f));
                        for(int u=0;u<=N&&clear;u++)for(int v=0;v<=N-u;v++)
                        {
                            var p=R10W2(a+(bb-a)*((float)u/N)+(c-a)*((float)v/N));
                            // Tiny tolerance only at a direct zebra ramp's road seam.
                            if(pavement.Height(p,out _) && (w.type!=1||Vector2.Distance(p,head)>.20f))
                            {clear=false;break;}
                        }
                    }
                    if(clear){trial=b;break;}
                }
                if(trial==null)continue;
                for(int i=0;i+2<trial.Triangles.Count;i+=3)
                    result.Triangle(trial.Vertices[trial.Triangles[i]],trial.Vertices[trial.Triangles[i+1]],trial.Vertices[trial.Triangles[i+2]],true);
                sidewalk.Add(trial); // no duplicate overlapping strips from neighbouring candidates.
            }
            AddMesh("Трамвай №10 · примыкания тротуаров",result,materials[2],collision,physics[2]);
        }
    }
}
