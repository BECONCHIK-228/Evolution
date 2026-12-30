using UnityEngine;

namespace Panos.City
{
    // Attach to a dedicated ground mesh in a city chunk prefab. Its optional
    // MeshCollider must use the same readable mesh as the renderer.
    [DisallowMultipleComponent, RequireComponent(typeof(MeshFilter),typeof(MeshRenderer))]
    [AddComponentMenu("pAnos/Кемерово/Покрытие для кисти сброса")]
    public sealed class CityGroundSurface : MonoBehaviour
    {
        [Tooltip("Слой сброса для всей сетки. Для разных слоёв используйте отдельные объекты.")]
        public CityGroundClearance.Layer layer=CityGroundClearance.Layer.Walks;

#if UNITY_EDITOR
        void OnValidate()
        {
            var mesh=GetComponent<MeshFilter>().sharedMesh;
            if(!mesh)return;
            if(!mesh.isReadable)
                Debug.LogWarning("Для сброса покрытия включите Read/Write в настройках импорта модели.",this);
            if(TryGetComponent<MeshCollider>(out var c)&&c.sharedMesh!=mesh)
                Debug.LogWarning("Для сброса покрытия назначьте в MeshCollider ту же сетку, что и в MeshFilter.",this);
        }
#endif
    }
}
