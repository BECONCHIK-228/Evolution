// Rail axes: © OpenStreetMap contributors, https://www.openstreetmap.org/copyright.
// Heights are an approximate grade in the game's flat terrain datum (not surveyed).
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityChunk
    {
        const float Route10DeckTop = .092f;
        // The Logovoye overpass crosses a road as a genuine flyover. Its sister rail uses the
        // independent rise from the flat shared Kuznetsky deck, never lifting the car lanes.
        public static float Route10FlyoverRise(float z)
        {
            float t = Mathf.Clamp01((z + 1642f) / 227f);
            return 5.70f * Mathf.Pow(Mathf.Max(0, Mathf.Sin(Mathf.PI * t)), 1.5f);
        }
        // Mapped railway=tram / bridge=yes: way 76922944.
        static readonly Vector2[] R10RiverL = {
            new(-2024.3589f, -2252.5045f),
            new(-1943.6101f, -2089.5098f),
            new(-1835.0451f, -1873.4933f),
            new(-1788.3854f, -1783.4132f),
            new(-1755.5041f, -1718.0906f),
            new(-1734.2135f, -1677.0247f),
        };
        // Mapped railway=tram / bridge=yes: way 321889722.
        static readonly Vector2[] R10RiverR = {
            new(-2021.1213f, -2253.7402f),
            new(-1939.3166f, -2091.2130f),
            new(-1830.8464f, -1873.3598f),
            new(-1786.0774f, -1785.2834f),
            new(-1752.2476f, -1719.9274f),
            new(-1731.3301f, -1678.5498f),
        };
        // Mapped railway=tram / bridge=yes: way 82507414.
        static readonly Vector2[] R10ViaductL = {
            new(-1719.9513f, -1648.0000f),
            new(-1719.0857f, -1646.3000f),
            new(-1717.9026f, -1643.9823f),
            new(-1717.2812f, -1642.8372f),
            new(-1716.8356f, -1642.0638f),
            new(-1716.3761f, -1641.2974f),
            new(-1715.2035f, -1639.3916f),
            new(-1713.5769f, -1636.7118f),
            new(-1711.2680f, -1632.8796f),
            new(-1709.8963f, -1630.5800f),
            new(-1708.3041f, -1627.8981f),
            new(-1706.2684f, -1624.4456f),
            new(-1704.0026f, -1620.6060f),
            new(-1701.9438f, -1617.1614f),
            new(-1700.3309f, -1614.4987f),
            new(-1698.9458f, -1612.2294f),
            new(-1697.3366f, -1609.5894f),
            new(-1696.6396f, -1608.4639f),
            new(-1695.9501f, -1607.3737f),
            new(-1694.3190f, -1604.8374f),
            new(-1692.4484f, -1601.9284f),
            new(-1690.5606f, -1599.0176f),
            new(-1688.8962f, -1596.4746f),
            new(-1687.2249f, -1593.9371f),
            new(-1685.5538f, -1591.4028f),
            new(-1683.6558f, -1588.5042f),
            new(-1681.3286f, -1584.8591f),
            new(-1680.6032f, -1583.7772f),
            new(-1679.1108f, -1581.6348f),
            new(-1678.3732f, -1580.5581f),
            new(-1677.1575f, -1578.7547f),
            new(-1675.7105f, -1576.5829f),
            new(-1673.0825f, -1572.5876f),
            new(-1671.6598f, -1570.4053f),
            new(-1670.2431f, -1568.2262f),
            new(-1668.8312f, -1566.0562f),
            new(-1667.4223f, -1563.9007f),
            new(-1665.3106f, -1560.6959f),
            new(-1663.2096f, -1557.5072f),
            new(-1662.2884f, -1556.0849f),
            new(-1661.8354f, -1555.3687f),
            new(-1660.5352f, -1553.1790f),
            new(-1660.0823f, -1552.4626f),
            new(-1659.8452f, -1552.1118f),
            new(-1659.3528f, -1551.4458f),
            new(-1658.0519f, -1549.8380f),
            new(-1657.3002f, -1548.8469f),
            new(-1656.5616f, -1547.8421f),
            new(-1655.8305f, -1546.8273f),
            new(-1654.6482f, -1545.0881f),
            new(-1654.4041f, -1544.7454f),
            new(-1654.1513f, -1544.4101f),
            new(-1653.8874f, -1544.0848f),
            new(-1653.6122f, -1543.7729f),
            new(-1653.3264f, -1543.4720f),
            new(-1652.7315f, -1542.8928f),
            new(-1651.8126f, -1542.0434f),
            new(-1650.2818f, -1540.5950f),
            new(-1648.7204f, -1539.1526f),
            new(-1647.7974f, -1538.2561f),
            new(-1647.4838f, -1537.9655f),
            new(-1647.1621f, -1537.6870f),
            new(-1646.8293f, -1537.4251f),
            new(-1646.4824f, -1537.1847f),
            new(-1646.1151f, -1536.9647f),
            new(-1645.7377f, -1536.7664f),
            new(-1645.3520f, -1536.5857f),
            new(-1644.9602f, -1536.4185f),
            new(-1644.5641f, -1536.2607f),
            new(-1643.3702f, -1535.8028f),
            new(-1641.4113f, -1534.9865f),
            new(-1640.6254f, -1534.6646f),
            new(-1639.4413f, -1534.1873f),
            new(-1637.8506f, -1533.5574f),
            new(-1635.8446f, -1532.7716f),
            new(-1635.4426f, -1532.6103f),
            new(-1633.8400f, -1531.9343f),
            new(-1633.4365f, -1531.7703f),
            new(-1633.0301f, -1531.6134f),
            new(-1632.6202f, -1531.4661f),
            new(-1632.2058f, -1531.3309f),
            new(-1631.8020f, -1531.2134f),
            new(-1631.3955f, -1531.1068f),
            new(-1630.9868f, -1531.0091f),
            new(-1630.5763f, -1530.9182f),
            new(-1630.1647f, -1530.8322f),
            new(-1628.9286f, -1530.5820f),
            new(-1628.5181f, -1530.4944f),
            new(-1628.1091f, -1530.4013f),
            new(-1626.8869f, -1530.1093f),
            new(-1624.0430f, -1529.4162f),
            new(-1623.6360f, -1529.3208f),
            new(-1623.2272f, -1529.2320f),
            new(-1621.9975f, -1528.9772f),
            new(-1621.5890f, -1528.8871f),
            new(-1621.1825f, -1528.7896f),
            new(-1620.7787f, -1528.6822f),
            new(-1620.3783f, -1528.5620f),
            new(-1619.9822f, -1528.4263f),
            new(-1619.5671f, -1528.2629f),
            new(-1619.1590f, -1528.0822f),
            new(-1618.7565f, -1527.8876f),
            new(-1618.3582f, -1527.6828f),
            new(-1616.7784f, -1526.8307f),
            new(-1616.3798f, -1526.6270f),
            new(-1615.9770f, -1526.4325f),
            new(-1614.3488f, -1525.6878f),
            new(-1613.9463f, -1525.4938f),
            new(-1613.5491f, -1525.2903f),
            new(-1613.1591f, -1525.0739f),
            new(-1612.7778f, -1524.8416f),
            new(-1612.4435f, -1524.6158f),
            new(-1612.1186f, -1524.3765f),
            new(-1611.8014f, -1524.1264f),
            new(-1611.4900f, -1523.8682f),
            new(-1610.2633f, -1522.8094f),
            new(-1609.9518f, -1522.5518f),
            new(-1609.6317f, -1522.3041f),
            new(-1608.3041f, -1521.3623f),
            new(-1607.9834f, -1521.1156f),
            new(-1607.6762f, -1520.8550f),
            new(-1607.3872f, -1520.5759f),
            new(-1607.1210f, -1520.2736f),
            new(-1606.8686f, -1519.9242f),
            new(-1606.6482f, -1519.5541f),
            new(-1606.4524f, -1519.1683f),
            new(-1606.2738f, -1518.7715f),
            new(-1605.7661f, -1517.5640f),
            new(-1605.5813f, -1517.1719f),
            new(-1604.5758f, -1515.2610f),
            new(-1604.3823f, -1514.8762f),
            new(-1604.0250f, -1514.0940f),
            new(-1603.7373f, -1513.3471f),
            new(-1603.4825f, -1512.5891f),
            new(-1602.8809f, -1510.6845f),
            new(-1602.0215f, -1508.1365f),
            new(-1601.1618f, -1505.5917f),
            new(-1600.3121f, -1503.0852f),
            new(-1599.4837f, -1500.6536f),
            new(-1598.3727f, -1497.4082f),
            new(-1597.1151f, -1493.7533f),
            new(-1596.4142f, -1491.7219f),
            new(-1595.5720f, -1489.2839f),
            new(-1594.7293f, -1486.8460f),
            new(-1593.8864f, -1484.4082f),
            new(-1593.0434f, -1481.9704f),
            new(-1592.2003f, -1479.5320f),
            new(-1591.3579f, -1477.0927f),
            new(-1590.5170f, -1474.6514f),
            new(-1589.6811f, -1472.2073f),
            new(-1588.7268f, -1469.3470f),
            new(-1588.3023f, -1468.1261f),
            new(-1587.8793f, -1466.9756f),
            new(-1586.7144f, -1463.9216f),
            new(-1585.2902f, -1460.0949f),
            new(-1584.5252f, -1458.0284f),
            new(-1583.7475f, -1455.9239f),
            new(-1582.9705f, -1453.8192f),
            new(-1582.0390f, -1451.2925f),
            new(-1580.9119f, -1448.2271f),
            new(-1579.6482f, -1444.7740f),
            new(-1578.3909f, -1441.3185f),
            new(-1577.1124f, -1437.7871f),
            new(-1576.1985f, -1435.2551f),
            new(-1575.2860f, -1432.7236f),
            new(-1574.3740f, -1430.1918f),
            new(-1573.4618f, -1427.6599f),
            new(-1572.5489f, -1425.1273f),
            new(-1571.6351f, -1422.5947f),
            new(-1570.7206f, -1420.0627f),
            new(-1569.8067f, -1417.5325f),
            new(-1568.6082f, -1414.1567f),
            new(-1567.9661f, -1412.5121f),
            new(-1566.9244f, -1410.0000f),
        };
        // Mapped railway=tram / bridge=yes: way 321887565.
        static readonly Vector2[] R10ViaductR = {
            new(-1715.2854f, -1648.0000f),
            new(-1713.4729f, -1644.4196f),
            new(-1711.4476f, -1640.5195f),
            new(-1709.9964f, -1637.8127f),
            new(-1709.3604f, -1636.6601f),
            new(-1708.4986f, -1635.1293f),
            new(-1706.5151f, -1631.6986f),
            new(-1705.4012f, -1629.7947f),
            new(-1704.0626f, -1627.5099f),
            new(-1702.9465f, -1625.6074f),
            new(-1701.6050f, -1623.3284f),
            new(-1699.5804f, -1619.9209f),
            new(-1697.9941f, -1617.2769f),
            new(-1696.4044f, -1614.6319f),
            new(-1694.8387f, -1611.9705f),
            new(-1694.1508f, -1610.8391f),
            new(-1693.4499f, -1609.7447f),
            new(-1691.7746f, -1607.2174f),
            new(-1689.8907f, -1604.3160f),
            new(-1688.0085f, -1601.4182f),
            new(-1685.4042f, -1597.4445f),
            new(-1683.7365f, -1594.9201f),
            new(-1682.0643f, -1592.3966f),
            new(-1680.3922f, -1589.8715f),
            new(-1678.7218f, -1587.3444f),
            new(-1676.3891f, -1583.8542f),
            new(-1674.0721f, -1580.3695f),
            new(-1672.2266f, -1577.5748f),
            new(-1670.3905f, -1574.7743f),
            new(-1667.8865f, -1570.9169f),
            new(-1665.8623f, -1567.7573f),
            new(-1664.5316f, -1565.6463f),
            new(-1663.2380f, -1563.5155f),
            new(-1662.5675f, -1562.4663f),
            new(-1661.8819f, -1561.4811f),
            new(-1660.4725f, -1559.5357f),
            new(-1659.3307f, -1557.8857f),
            new(-1658.2081f, -1556.2140f),
            new(-1657.1236f, -1554.5035f),
            new(-1656.4504f, -1553.4901f),
            new(-1655.6886f, -1552.4355f),
            new(-1654.3825f, -1550.7037f),
            new(-1653.6101f, -1549.6528f),
            new(-1653.1193f, -1548.9292f),
            new(-1652.1751f, -1547.4471f),
            new(-1651.6857f, -1546.7254f),
            new(-1651.4289f, -1546.3775f),
            new(-1651.1610f, -1546.0413f),
            new(-1650.8798f, -1545.7190f),
            new(-1650.5957f, -1545.4221f),
            new(-1650.3025f, -1545.1384f),
            new(-1650.0017f, -1544.8656f),
            new(-1649.3830f, -1544.3450f),
            new(-1648.1164f, -1543.3439f),
            new(-1647.1730f, -1542.5796f),
            new(-1646.5379f, -1542.0753f),
            new(-1645.5730f, -1541.3291f),
            new(-1644.2652f, -1540.3464f),
            new(-1642.9640f, -1539.3197f),
            new(-1642.6322f, -1539.0699f),
            new(-1642.2944f, -1538.8291f),
            new(-1641.9488f, -1538.6005f),
            new(-1641.5938f, -1538.3873f),
            new(-1641.2274f, -1538.1926f),
            new(-1640.8362f, -1538.0115f),
            new(-1640.4372f, -1537.8493f),
            new(-1640.0316f, -1537.7029f),
            new(-1639.6207f, -1537.5693f),
            new(-1639.2055f, -1537.4457f),
            new(-1638.7873f, -1537.3290f),
            new(-1637.5268f, -1536.9908f),
            new(-1637.1087f, -1536.8721f),
            new(-1636.6935f, -1536.7454f),
            new(-1634.2158f, -1535.9605f),
            new(-1632.5652f, -1535.4462f),
            new(-1630.9147f, -1534.9429f),
            new(-1629.2628f, -1534.4512f),
            new(-1628.0224f, -1534.0894f),
            new(-1626.7803f, -1533.7329f),
            new(-1625.5365f, -1533.3804f),
            new(-1623.8764f, -1532.9146f),
            new(-1623.0459f, -1532.6826f),
            new(-1622.6296f, -1532.5693f),
            new(-1622.2119f, -1532.4605f),
            new(-1620.9555f, -1532.1436f),
            new(-1620.5375f, -1532.0357f),
            new(-1620.1208f, -1531.9240f),
            new(-1619.7061f, -1531.8067f),
            new(-1619.2938f, -1531.6823f),
            new(-1618.8846f, -1531.5492f),
            new(-1618.4789f, -1531.4055f),
            new(-1618.0718f, -1531.2477f),
            new(-1617.6695f, -1531.0787f),
            new(-1617.2712f, -1530.9006f),
            new(-1616.4832f, -1530.5247f),
            new(-1615.3103f, -1529.9410f),
            new(-1614.5246f, -1529.5613f),
            new(-1614.1266f, -1529.3818f),
            new(-1613.7242f, -1529.2102f),
            new(-1612.5091f, -1528.7092f),
            new(-1612.1079f, -1528.5354f),
            new(-1611.7118f, -1528.3527f),
            new(-1611.3227f, -1528.1576f),
            new(-1610.9426f, -1527.9467f),
            new(-1610.5735f, -1527.7166f),
            new(-1610.2158f, -1527.4646f),
            new(-1609.8718f, -1527.1951f),
            new(-1609.5391f, -1526.9113f),
            new(-1609.2152f, -1526.6162f),
            new(-1608.8976f, -1526.3129f),
            new(-1607.9586f, -1525.3849f),
            new(-1607.3195f, -1524.7818f),
            new(-1606.9875f, -1524.4936f),
            new(-1606.6466f, -1524.2133f),
            new(-1605.6076f, -1523.3860f),
            new(-1605.2685f, -1523.1035f),
            new(-1604.9391f, -1522.8120f),
            new(-1604.6233f, -1522.5080f),
            new(-1604.3249f, -1522.1882f),
            new(-1604.0476f, -1521.8493f),
            new(-1603.8013f, -1521.4930f),
            new(-1603.5839f, -1521.1193f),
            new(-1603.3886f, -1520.7320f),
            new(-1603.2088f, -1520.3353f),
            new(-1602.6953f, -1519.1284f),
            new(-1602.5105f, -1518.7339f),
            new(-1601.7148f, -1517.1842f),
            new(-1601.3260f, -1516.4042f),
            new(-1600.9678f, -1515.6098f),
            new(-1600.6654f, -1514.8390f),
            new(-1600.3900f, -1514.0573f),
            new(-1599.7457f, -1512.0836f),
            new(-1598.4098f, -1508.1417f),
            new(-1597.2343f, -1504.5767f),
            new(-1596.8281f, -1503.3771f),
            new(-1595.8230f, -1500.5248f),
            new(-1594.8252f, -1497.6718f),
            new(-1593.9769f, -1495.2254f),
            new(-1592.9893f, -1492.3715f),
            new(-1592.1437f, -1489.9259f),
            new(-1591.1574f, -1487.0729f),
            new(-1590.3119f, -1484.6278f),
            new(-1589.3251f, -1481.7758f),
            new(-1588.4784f, -1479.3321f),
            new(-1587.4881f, -1476.4835f),
            new(-1586.2071f, -1472.8264f),
            new(-1584.9112f, -1469.1768f),
            new(-1584.1836f, -1467.1522f),
            new(-1583.4504f, -1465.1291f),
            new(-1582.5645f, -1462.7027f),
            new(-1581.6738f, -1460.2768f),
            new(-1580.9291f, -1458.2555f),
            new(-1580.1831f, -1456.2342f),
            new(-1579.4363f, -1454.2134f),
            new(-1578.6887f, -1452.1933f),
            new(-1577.4879f, -1448.9641f),
            new(-1576.1374f, -1445.3275f),
            new(-1574.9690f, -1442.0473f),
            new(-1573.6465f, -1438.3578f),
            new(-1572.6140f, -1435.4878f),
            new(-1571.5803f, -1432.6170f),
            new(-1570.5463f, -1429.7462f),
            new(-1569.3636f, -1426.4655f),
            new(-1568.0304f, -1422.7753f),
            new(-1567.2882f, -1420.7257f),
            new(-1566.5447f, -1418.6754f),
            new(-1565.3746f, -1415.3870f),
            new(-1564.9089f, -1414.1631f),
            new(-1564.4183f, -1412.9462f),
            new(-1563.7460f, -1411.3311f),
            new(-1563.1774f, -1410.0000f),
        };
        // Connecting mapped tram way 76922936.
        static readonly Vector2[] R10SouthL = {
            new(-2187.4688f, -2688.0886f),
            new(-2182.7579f, -2676.8564f),
            new(-2113.1509f, -2505.6351f),
            new(-2050.4425f, -2320.1871f),
            new(-2042.5257f, -2296.7208f),
            new(-2035.3867f, -2278.3085f),
            new(-2030.8908f, -2268.0893f),
            new(-2024.3589f, -2252.5045f),
        };
        // Connecting mapped tram way 311433110.
        static readonly Vector2[] R10SouthR = {
            new(-2189.3531f, -2703.3505f),
            new(-2183.7191f, -2689.3799f),
            new(-2110.7227f, -2509.9320f),
            new(-2045.7823f, -2321.1333f),
            new(-2039.1428f, -2300.3944f),
            new(-2033.8754f, -2285.2660f),
            new(-2027.8809f, -2269.3807f),
            new(-2021.1213f, -2253.7402f),
        };
        // Connecting mapped tram way 137843431.
        static readonly Vector2[] R10NorthL = {
            new(-1735.7529f, -1680.0000f),
            new(-1734.5952f, -1677.7747f),
            new(-1733.8270f, -1676.2490f),
            new(-1732.6879f, -1673.9104f),
            new(-1731.5481f, -1671.5720f),
            new(-1730.4056f, -1669.2350f),
            new(-1729.2630f, -1666.8980f),
            new(-1728.1204f, -1664.5610f),
            new(-1726.9779f, -1662.2239f),
            new(-1725.8354f, -1659.8870f),
            new(-1724.6925f, -1657.5501f),
            new(-1723.1650f, -1654.4365f),
            new(-1721.6270f, -1651.3289f),
            new(-1720.2651f, -1648.6179f),
            new(-1719.2815f, -1646.6868f),
            new(-1718.1035f, -1644.3669f),
            new(-1717.4920f, -1643.2171f),
            new(-1716.7976f, -1642.0000f),
        };
        // Connecting mapped tram way 321887566.
        static readonly Vector2[] R10NorthR = {
            new(-1732.0698f, -1680.0000f),
            new(-1731.3300f, -1678.5500f),
            new(-1730.7361f, -1677.4125f),
            new(-1729.5331f, -1675.1454f),
            new(-1728.1338f, -1672.4982f),
            new(-1726.9352f, -1670.2288f),
            new(-1725.5369f, -1667.5810f),
            new(-1724.3384f, -1665.3116f),
            new(-1722.9400f, -1662.6639f),
            new(-1721.7414f, -1660.3945f),
            new(-1720.3431f, -1657.7470f),
            new(-1718.3540f, -1653.9597f),
            new(-1716.3858f, -1650.1612f),
            new(-1715.0292f, -1647.4923f),
            new(-1713.6733f, -1644.8115f),
            new(-1712.2220f, -1642.0000f),
        };
        public static float Route10RiverRise(float x,float z) => 0f;
        // IDs are the ordinary motor and foot roads of the original KMC1 mesh. Only elevations
        // change: asphalt, traffic directions, surface picking, authored lane markings and collisions
        // are all rendered by the same road implementation as before. Underpassing IDs are excluded.
        static readonly System.Collections.Generic.HashSet<long> R10Core = new() { 76922941,85041829,1314423505,1363200840,76922957,34085446,1280534812,1280746683,1314423506 };
        // Only the mapped gallery, its stairs and the north access ramp are elevated. Motor
        // exits, bridge carriageways and their ordinary sidewalks are on the common flat datum.
        static readonly System.Collections.Generic.Dictionary<long,Vector3[]> R10Elevated = new(){
            {137844640,new Vector3[]{new(-1679.4283f,5.5726f,-1515.9892f),new(-1678.9035f,5.5817f,-1516.4456f),new(-1664.0184f,5.6918f,-1525.3400f),new(-1655.5009f,5.6945f,-1531.0953f),new(-1650.0945f,5.6508f,-1536.2605f),new(-1651.6437f,5.6341f,-1537.4850f),new(-1656.1585f,5.5728f,-1541.0028f),new(-1661.7230f,5.3129f,-1550.4538f),new(-1658.0176f,5.2420f,-1552.4242f),new(-1641.7730f,4.7261f,-1563.8679f)}},
            {137844641,new Vector3[]{new(-1641.7730f,4.7261f,-1563.8679f),new(-1653.7240f,0.0000f,-1591.5086f)}},
            {808439196,new Vector3[]{new(-1741.7762f,0.0000f,-1424.2726f),new(-1728.4467f,0.6076f,-1423.8830f),new(-1723.2552f,2.5505f,-1466.2069f),new(-1679.4283f,5.5726f,-1515.9892f)}},
            {986389690,new Vector3[]{new(-1649.8984f,0.0000f,-1508.2190f),new(-1664.0184f,5.6918f,-1525.3400f)}},
            {1171481132,new Vector3[]{new(-1745.5639f,0.0000f,-1269.0480f),new(-1741.6561f,0.0000f,-1275.3932f),new(-1739.6200f,0.0000f,-1279.2115f),new(-1737.8558f,0.0000f,-1289.0522f),new(-1736.1738f,0.0000f,-1295.9874f),new(-1733.6002f,0.0000f,-1300.5738f),new(-1729.7999f,0.0000f,-1307.7428f),new(-1726.6635f,0.0000f,-1316.5816f),new(-1722.9707f,0.0000f,-1325.8769f),new(-1717.0394f,0.0000f,-1346.5824f),new(-1714.6935f,0.0000f,-1354.0742f),new(-1709.7676f,0.0000f,-1367.8445f),new(-1706.4099f,0.0000f,-1378.7093f),new(-1702.8309f,0.0000f,-1385.7559f),new(-1700.4786f,0.0000f,-1395.0511f),new(-1695.8942f,0.0000f,-1409.2667f),new(-1690.0768f,0.5491f,-1426.8330f),new(-1686.8266f,1.1787f,-1437.8091f),new(-1684.8158f,1.9193f,-1451.1230f),new(-1681.2368f,2.6722f,-1464.3367f),new(-1677.9866f,3.1672f,-1472.7302f),new(-1677.3163f,3.4957f,-1478.6636f),new(-1678.4356f,3.9432f,-1486.7231f),new(-1679.4410f,4.3960f,-1494.8940f),new(-1679.2197f,4.7776f,-1501.8293f),new(-1678.9983f,5.2333f,-1510.1115f),new(-1678.9035f,5.5817f,-1516.4456f)}},
        };
        bool R10Active() { var n=Resources.Load<TramNetwork>(TramNetwork.Resource);return n && n.HasRoute(10); }
        static float R10PathLevel(long way,float x,float z) {
            // Both car carriageways descend together; the shared XY node of the elevated gallery
            // is not a shared height/grade junction with the ground-level road or its lower exit.
            if (R10Core.Contains(way))return Route10RiverRise(x,z);
            if (way==137844640) return Route10FlyoverRise(z);
            if(!R10Elevated.TryGetValue(way,out var path))return 0;
            float best=float.MaxValue,result=0;
            for(int i=1;i<path.Length;i++){
                var a=path[i-1];var b=path[i];float dx=b.x-a.x,dz=b.z-a.z;
                float t=Mathf.Clamp01(((x-a.x)*dx+(z-a.z)*dz)/Mathf.Max(.0001f,dx*dx+dz*dz));
                float sx=x-a.x-dx*t, sz=z-a.z-dz*t,sd=sx*sx+sz*sz;
                if(sd<best){best=sd;result=Mathf.Lerp(a.y,b.y,t);}
            }
            return result;
        }
        void ApplyRoute10ApproachElevation(Road road){
            if (Cell.x < -3 || Cell.x > -2 || Cell.y < -3 || Cell.y > -2) return;
            GradeBankPassage(road);
            if(!long.TryParse(road.Id,out long id))return;
            long way=id/1024; if (!R10Elevated.ContainsKey(way))return;
            if(!R10Active())return;
            var org=new Vector3(Cell.x*1024f,0,Cell.y*1024f);
            // Keep original motor-road and ordinary footway points. Only the raised pedestrian
            // gallery and access paths require dense height sampling.
            var result = new System.Collections.Generic.List<Vector3>(road.Points.Length*2);
            Vector3 Elevate(Vector3 pt){var w=pt+org;pt.y=R10PathLevel(way,w.x,w.z);return pt;}
            for(int i=1;i<road.Points.Length;i++){
                var a=road.Points[i-1];var b=road.Points[i];
                int n=Mathf.Max(1,Mathf.CeilToInt(Vector2.Distance(new Vector2(a.x,a.z),new Vector2(b.x,b.z))/3f));
                for(int j=0;j<n;j++)result.Add(Elevate(Vector3.Lerp(a,b,(float)j/n)));
            }
            if(road.Points.Length>0)result.Add(Elevate(road.Points[^1]));
            road.Points=result.ToArray();
        }
        static float R10PlatformW(float z) {
            return 2.85f*Mathf.SmoothStep(0,1,Mathf.Clamp01((z+1578)/7f))*Mathf.SmoothStep(0,1,Mathf.Clamp01((-1528-z)/9f));
        }
        // The bridge is monotone in northing. Use the same northing for rail and deck grades.
        static float Route10X(Vector2[] p, float z)
        {
            int i = 1;
            while (i < p.Length - 1 && p[i].y < z) i++;
            var a = p[i-1]; var b = p[i];
            return a.x + (b.x-a.x) * (z-a.y) / (b.y-a.y);
        }
        // Intersect an offset polyline with a horizontal cut at z. Miter joins keep the outer
        // verge the same width around a turn; a simple x offset would narrow it on oblique bends.
        static Vector2[] Route10Offset(Vector2[] line, float width)
        {
            var outp = new Vector2[line.Length];
            Vector2 Side(Vector2 d) => new Vector2(d.y, -d.x).normalized;
            for (int i=0;i<line.Length;i++) {
                var a = Side(line[i]-line[Mathf.Max(0,i-1)]);
                var b = Side(line[Mathf.Min(line.Length-1,i+1)]-line[i]);
                if (a.sqrMagnitude==0) a=b;
                if (b.sqrMagnitude==0) b=a;
                var m = (a+b).normalized;
                outp[i]=line[i]+m*(width/Mathf.Max(.5f,Vector2.Dot(a,m)));
            }
            return outp;
        }
        void BuildRoute10Bridges(Material[] materials, PhysicsMaterial[] physics, bool collisions)
        {
            if (Cell.x != -2 || Cell.y < -3 || Cell.y > -2) return;
            var network=Resources.Load<TramNetwork>(TramNetwork.Resource);
            if (!network || !network.HasRoute(10)) return;
            var origin = new Vector3(Cell.x*1024f,0,Cell.y*1024f);
            var deck=new MeshBuffer(); var steel=new MeshBuffer(); var piers=new MeshBuffer();
            var walkGuards=new MeshBuffer();
            var viaductLeft=Route10Offset(R10ViaductL,-1.98f);var viaductRight=Route10Offset(R10ViaductR,1.98f);
            float PlatformBoundary(Vector2[] edge,float z) {
                float dx=(Route10X(edge,z+.2f)-Route10X(edge,z-.2f))/.4f;
                // Ease the 0.21 m difference between the flat approach slab and the thicker
                // viaduct shoulder; platform width itself remains a smooth longitudinal profile.
                float shoulder=.21f*Mathf.SmoothStep(0,1,Mathf.Clamp01((z+1645.2651f)/8f))*
                    Mathf.SmoothStep(0,1,Mathf.Clamp01((-1413.2297f-z)/8f));
                float extra=R10PlatformW(z)+shoulder-.21f;
                return Route10X(edge,z)+(edge==viaductLeft?-1:1)*extra*Mathf.Sqrt(1+dx*dx);
            }
            float DistanceToWalk(long id,Vector3 local) {
                var w=local+origin;var q=new Vector2(w.x,w.z);
                if(!R10Elevated.TryGetValue(id,out var path))return float.PositiveInfinity;
                float best=float.PositiveInfinity;
                for(int k=1;k<path.Length;k++){
                    var a=new Vector2(path[k-1].x,path[k-1].z);var b=new Vector2(path[k].x,path[k].z);
                    var v=b-a;float t=Mathf.Clamp01(Vector2.Dot(q-a,v)/Mathf.Max(.0001f,v.sqrMagnitude));
                    best=Mathf.Min(best,(q-a-v*t).sqrMagnitude);
                }
                return Mathf.Sqrt(best);
            }
            bool GalleryAccess(Vector3 p) => p.z+origin.z > -1570 && p.z+origin.z < -1512 && DistanceToWalk(137844640,p)<1.40f;
            void Span(Vector2[] l, Vector2[] r, bool high, float cutFrom=float.NegativeInfinity, float cutTo=float.PositiveInfinity)
            {
                var left = high?viaductLeft:Route10Offset(l,-1.77f);
                var right = high?viaductRight:Route10Offset(r,1.77f);
                float from=Mathf.Max(cutFrom,Mathf.Max(Cell.y*1024f,Mathf.Min(l[0].y,r[0].y)));
                float to=Mathf.Min(cutTo,Mathf.Min((Cell.y+1)*1024f,Mathf.Max(l[^1].y,r[^1].y)));
                if (to<=from) return;
                Vector3 Point(Vector2[] p, float z) {
                    float x=Route10X(p,z);
                    if(high)x=PlatformBoundary(p,z);
                    return new Vector3(x,Route10DeckTop+Route10RiverRise(x,z)+(high?Route10FlyoverRise(z):0),z)-origin;
                }
                float depth=high ?.50f:.16f;
                Vector3 down=Vector3.down*depth;
                // Keep all survey breakpoints and a max 0.60 m sampling distance in northing.
                var cuts = new System.Collections.Generic.SortedSet<float>{from,to};
                foreach(var p in left)if(p.y>from && p.y<to)cuts.Add(p.y);
                foreach(var p in right)if(p.y>from && p.y<to)cuts.Add(p.y);
                int n=Mathf.CeilToInt((to-from)/.60f);
                for(int i=1;i<n;i++)cuts.Add(Mathf.Lerp(from,to,(float)i/n));
                float prev=from;
                foreach(float end in cuts) {
                    if(end-prev<.001f)continue;
                    var a=Point(left,prev);var b=Point(right,prev);var c=Point(right,end);var d=Point(left,end);
                    deck.Quad(a,d,c,b,true); deck.Quad(a+down,b+down,c+down,d+down);
                    deck.Quad(a,a+down,d+down,d);deck.Quad(b,c,c+down,b+down);
                    if(high){
                        // Only the width of the connecting footway is an opening, not an entire Z-band.
                        void Edge(Vector3 u,Vector3 v){
                            if(GalleryAccess((u+v)*.5f))return;
                            Box(walkGuards,u,v,.13f,.26f);
                            Tube(walkGuards,u+Vector3.up*.92f,v+Vector3.up*.92f,.036f,5);
                            Tube(walkGuards,u+Vector3.up*.60f,v+Vector3.up*.60f,.025f,5);
                        }
                        Edge(a,d);Edge(b,c);
                    }
                    prev=end;
                }
                // Do not cap internal streaming boundaries; external fascia is visible from below.
                if(from>Cell.y*1024f+.001f){var a=Point(left,from);var b=Point(right,from);deck.Quad(a,b,b+down,a+down);}
                if(to<(Cell.y+1)*1024f-.001f){var a=Point(left,to);var b=Point(right,to);deck.Quad(a,a+down,b+down,b);}
                if(!high)return;
                for(float z=Mathf.Ceil(from/2.5f)*2.5f;z<to;z+=2.5f){
                    foreach(var side in new[]{left,right}){var p=Point(side,z);if(GalleryAccess(p))continue;Tube(walkGuards,p+Vector3.up*.25f,p+Vector3.up*.91f,.036f,5);}
                }
                // Positions clear of the actual road polygons: spans remain free over traffic below.
                foreach(float z in new[]{-1571f,-1500f})if(z>=from && z<to) {
                    var p=(Point(left,z)+Point(right,z))*.5f;
                    float h=p.y-depth; if(h<.2f)continue;
                    var f=p;f.y=0;Box(piers,f+Vector3.left*.8f,f+Vector3.right*.8f,1.05f,h);
                }
            }
            Span(R10RiverL,R10RiverR,false);
            Span(R10SouthL,R10SouthR,false,-2385f,-2253.7402f);
            Span(R10NorthL,R10NorthR,false,-1677.0247f,-1645.2651f);
            Span(R10ViaductL,R10ViaductR,true,-1645.2651f,-1413.2297f);
            // The newer Kuznetsky bridge is a low girder bridge: no invented arches.
            // Approximate 40.5 m superstructure resolves into source carriageways plus footways.
            // Against existing road meshes the structural top is LOWER, never another car surface.
            void RiverStructure(){
                var a0=R10RiverL[0];var a1=R10RiverR[0];var b0=R10RiverL[^1];var b1=R10RiverR[^1];
                var start=(a0+a1)*.5f;var end=(b0+b1)*.5f;var tangent=(end-start).normalized;
                var side=new Vector2(tangent.y,-tangent.x);
                float from=Mathf.Max(-2261f,Cell.y*1024f),to=Mathf.Min(-1669f,(Cell.y+1)*1024f);if(to<=from)return;
                Vector3 At(float z,float lateral,float dy){
                    // Sample the slight plan curvature instead of forcing the bridge onto a straight line.
                    float cz=z-lateral*side.y;
                    float x=(Route10X(R10RiverL,cz)+Route10X(R10RiverR,cz))*.5f+lateral*side.x;
                    return new Vector3(x,Route10RiverRise(x,z)+dy,z)-origin;
                }
                // Outside edges are 40.5 m apart measured perpendicular to travel.
                // Lateral handrails on the outer edges (not in the traffic lanes).
                float depth=.77f;
                int n=Mathf.CeilToInt((to-from)/3f);
                for(int i=0;i<n;i++){
                    float a=Mathf.Lerp(from,to,(float)i/n),b=Mathf.Lerp(from,to,(i+1f)/n);
                    var la=At(a,-20.25f,-.015f);var ra=At(a,20.25f,-.015f);var lb=At(b,-20.25f,-.015f);var rb=At(b,20.25f,-.015f);
                    var dn=Vector3.down*depth;
                    deck.Quad(la,lb,rb,ra,true);deck.Quad(la+dn,ra+dn,rb+dn,lb+dn);deck.Quad(la,la+dn,lb+dn,lb);deck.Quad(ra,rb,rb+dn,ra+dn);
                    foreach(float lat in new[]{-20f,20f}){
                        var pa=At(a,lat,.04f);var pb=At(b,lat,.04f);
                        Box(steel,pa,pb,.18f,.18f);
                        Tube(steel,pa+Vector3.up*1.03f,pb+Vector3.up*1.03f,.043f,6);
                        Tube(steel,pa+Vector3.up*.51f,pb+Vector3.up*.51f,.032f,6);
                        Tube(steel,pa+Vector3.up*.18f,pa+Vector3.up*1.01f,.044f,6);
                    }
                    // Rubber dividers sit within the edge of the tram passage, with a small regular joint.
                    foreach(float lat in new[]{-3.72f,3.72f}){
                        var pa=At(a,lat,.095f);var pb=At(Mathf.Max(a,b-.08f),lat,.095f);
                        Box(steel,pa,pb,.21f,.19f);
                    }
                }
                // Sparse slender single-arm lights on the outer edges of the newer bridge.
                foreach(float sign in new[]{-1f,1f})
                for(int i=1;i<=13;i++){
                    float z=start.y+(end.y-start.y)*(i+(sign>0 ? .4f:0))/14f;
                    if(z<from || z>=to)continue;
                    var basep=At(z,sign*19.42f,.06f);var tip=basep+Vector3.up*6.7f;
                    var inward=new Vector3(-sign*side.x,0,-sign*side.y);
                    Tube(steel,basep,tip,.074f,7);Tube(steel,tip,tip+inward*1.35f+Vector3.up*.27f,.04f,6);
                    Box(steel,tip+inward*1.1f+Vector3.up*.23f,tip+inward*1.7f+Vector3.up*.23f,.23f,.08f);
                }
                // Pairs of flared concrete pier stacks. Locations are approximate and avoid both riverside roads.
                for(int i=1;i<=7;i++){
                    float z=start.y+(end.y-start.y)*i/8f;
                    if(z<from || z>=to)continue;
                    foreach(float offset in new[]{-10.0f,10.0f}){
                        var p=At(z,offset,0); // deck center above ground
                        var ux=new Vector3(side.x,0,side.y);var uz=new Vector3(tangent.x,0,tangent.y);
                        Vector3 Corner(float h,float w,float e,int j){
                            var c=p;c.y=h;return c+ux*((j==0||j==3?-1:1)*w)+uz*((j<2?-1:1)*e);
                        }
                        float cap=p.y-depth-.015f;
                        void Section(float h0,float h1,float w0,float w1,float z0,float z1){
                            for(int j=0;j<4;j++){int k=(j+1)%4;piers.Quad(Corner(h0,w0,z0,j),Corner(h1,w1,z1,j),Corner(h1,w1,z1,k),Corner(h0,w0,z0,k));}
                        }
                        if(!TomIsActive())continue;
                        // All four sections are monotonically below the flat bridge soffit.
                        float baseY=TomRiverBed-.5f;
                        float shaftBase=Mathf.Min(TomRiverBed+.70f,cap-2.0f);
                        Section(baseY,shaftBase,1.9f,1.35f,1.45f,1.05f);
                        Section(shaftBase,cap-1.6f,1.35f,1.35f,1.05f,1.05f);
                        Section(cap-1.6f,cap-.27f,1.35f,3.95f,1.05f,1.3f);
                        Section(cap-.27f,cap,3.95f,3.95f,1.3f,1.3f);
                    }
                }
            }
            // Existing footways are raised once by ApplyRoute10ApproachElevation. This housing
            // supplies the *underside* and external handrails only; walkable top stays the original footway.
            void Walks(){
                if(Cell.y!=-2)return;
                foreach(long id in new long[]{137844640,137844641,808439196,986389690}){
                    var pts=R10Elevated[id];bool stairs=id!=137844640;
                    for(int i=1;i<pts.Length;i++){
                        var a=pts[i-1];var b=pts[i];
                        float len=Vector2.Distance(new Vector2(a.x,a.z),new Vector2(b.x,b.z));
                        int n=Mathf.Max(1,Mathf.CeilToInt(len/(stairs?.46f:1.55f)));
                        Vector3 O(float t){
                            var p=Vector3.Lerp(a,b,t);p.y=R10PathLevel(id,p.x,p.z);return p-origin;
                        }
                        for(int j=0;j<n;j++){
                            var u=O((float)j/n);var v=O((j+1f)/n);if(Mathf.Max(u.y,v.y)<.06f)continue;
                            var side=Vector3.Cross(Vector3.up,v-u).normalized*.90f;
                            var s0=u-side;var s1=u+side;var e0=v-side;var e1=v+side;var down=Vector3.down*.24f;
                            deck.Quad(s0+down,s1+down,e1+down,e0+down);deck.Quad(s0,s0+down,e0+down,e0);deck.Quad(s1,e1,e1+down,s1+down);
                            // Grazing raised tread noses stay out of the side/central carriageway and represent visible steps.
                            if(stairs && Mathf.Abs(v.y-u.y)>.008f)Box(steel,u-side,u+side,.050f,.050f);
                            foreach(float sign in new[]{-1f,1f}){
                                var p0=u+side*sign;var p1=v+side*sign;var m=(p0+p1)*.5f;
                                if(!stairs){
                                    // No transverse barriers in the supported tram/boarding area.
                                    // The gallery's spans out over the road have two continuous edges.
                                    var w=m+origin;
                                    if(w.x>=PlatformBoundary(viaductLeft,w.z)-.10f && w.x<=PlatformBoundary(viaductRight,w.z)+.10f)continue;
                                    // Keep the side of the gallery serving the branch stairs/path permeable.
                                    if(DistanceToWalk(986389690,m)<.85f || DistanceToWalk(1171481132,m)<.85f)continue;
                                }
                                Tube(walkGuards,p0+Vector3.up*.97f,p1+Vector3.up*.97f,.036f,6);
                                Tube(walkGuards,p0+Vector3.up*.55f,p1+Vector3.up*.55f,.026f,6);
                                if(!stairs || j%4==0)Tube(walkGuards,p0+Vector3.up*.015f,p0+Vector3.up*.97f,.034f,6);
                            }
                        }
                    }
                }
            }
            // Motor approaches are flat; the original raised-approach support pass stays guarded
            // for explicit elevated surfaces, adding no competing roadway.
            foreach(var r in Roads){
                if(!long.TryParse(r.Id,out long key))continue;long way=key/1024;
                if((!R10Core.Contains(way) && !R10Elevated.ContainsKey(way)) || r.Kind==0)continue;
                for(int i=1;i<r.Points.Length;i++){
                    var a=r.Points[i-1];var b=r.Points[i];var mid=(a+b)*.5f+origin;
                    if(Mathf.Max(a.y,b.y)<.13f || ((way==85041829 || way==76922941)&&mid.z>-2261 && mid.z< -1669))continue;
                    var side=Vector3.Cross(Vector3.up,b-a).normalized*(r.Width*.5f+.18f);
                    var la=a-side;var ra=a+side;var lb=b-side;var rb=b+side;var dn=Vector3.down*.32f;
                    deck.Quad(la+dn,ra+dn,rb+dn,lb+dn);deck.Quad(la,la+dn,lb+dn,lb);deck.Quad(ra,rb,rb+dn,ra+dn);
                }
            }
            RiverStructure();
            Walks();
            // Physics palette is indexed by ground type, not render material slot.
            var solid = collisions && physics != null && physics.Length > 2 ? physics[2] : null;
            AddMesh("Маршрут 10 · мостовые настилы",deck,materials[2],collisions,solid,CityRoadKit.Tint(CityRoadKit.Style.Concrete),transform);
            AddMesh("Маршрут 10 · ограждения путепровода",steel,materials[4],false,null,CityRoadKit.Tint(CityRoadKit.Style.Steel),transform);
            AddMesh("Маршрут 10 · перила пешеходных галерей",walkGuards,materials[4],collisions,solid,CityRoadKit.Tint(CityRoadKit.Style.Steel),transform);
            AddMesh("Маршрут 10 · промежуточные опоры",piers,materials[2],collisions,solid,CityRoadKit.Tint(CityRoadKit.Style.Concrete),transform);
        }
    }
}
