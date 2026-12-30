using System.Linq;
using UnityEngine;
namespace Panos.City
{
    public sealed partial class CityWorld
    {
#if UNITY_EDITOR
        [System.NonSerialized] bool groundClearanceEditorChildrenChecked;
        // A script reload may clear the nonserialized dictionaries while a
        // generated DontSave chunk remains in Scene. Such an orphan cannot be
        // adopted (its source/collider maps were lost). Rebuild it from source.
        // Never remove authored objects, registered/warm tiles or saved assets.
        public void DiscardStaleGroundClearanceEditorChunks()
        {
            if(Application.isPlaying||groundClearanceEditorChildrenChecked)return;
            groundClearanceEditorChildrenChecked=true;
            for(int i=transform.childCount-1;i>=0;i--)
            {
                var child=transform.GetChild(i);
                if(!child.name.StartsWith("Участок ",System.StringComparison.Ordinal)||
                   (child.gameObject.hideFlags&(HideFlags.DontSave|HideFlags.NotEditable))!=(HideFlags.DontSave|HideFlags.NotEditable)||
                   !child.TryGetComponent<CityChunk>(out var chunk)||
                   loaded.Values.Contains(chunk)||warm.Values.Any(e=>e.chunk==chunk))continue;
                DestroyChunk(child.gameObject);
            }
        }
#endif
        // Called only for a newly appended mask in the local editor. Undo/restore
        // rebuilds the exact source meshes; loaded tiles need no general regeneration
        // when all that changed is a subtractive overlay.
        public void InvalidateGroundClearanceWarmCache(){RestoreExactPhysicsInterest();ResetWarm();}
        public int ApplyGroundClearanceAppend(CityGroundClearance.Stamp[] stamps)
        {
            if(Application.isPlaying||stamps==null||stamps.Length==0)return 0;
            RestoreExactPhysicsInterest();ResetWarm();
            int count=0;
            foreach(var ch in LoadedChunks.Where(c=>c&&c.GroundClearancePotential(stamps)).ToArray())
            {
                if(!ch.ApplyGroundClearanceDelta(stamps))Rebuild(ch.Cell);
                count++;
            }
            softPhysicsDirty=registeredPhysicsDirty=true;
            Physics.SyncTransforms();return count;
        }
    }
}
