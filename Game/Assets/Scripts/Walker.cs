using UnityEngine;

namespace Panos
{
    // One local pawn for the prototype. Input stays separate from the district data.
    public sealed class Walker : MonoBehaviour
    {
        private CharacterController body;
        private Transform model, leftLeg, rightLeg, leftArm, rightArm;
        private Transform shinL,shinR,foreL,foreR;
        private Camera view;
        private float pitch, yaw, vertical, stride;
        private Vector3 previousSafe, velocity;
        private float jumpBuffer, grace;
        private const int VisualLayer = 2;

        private DistrictData district;
        public void Create(Camera cam,DistrictData data)
        {
            district=data;
            view = cam;
            body = gameObject.AddComponent<CharacterController>();
            body.center = new Vector3(0, .93f, 0);
            body.height = 1.86f;
            body.radius = .32f;
            body.stepOffset = .34f;
            body.skinWidth = .035f;
            model = new GameObject("Temporary character").transform;
            model.SetParent(transform, false);
            var basis = Resources.Load<Material>("Character");
            if (basis == null) throw new System.InvalidOperationException("URP Lit missing");
            var jacket = new Material(basis) { color = new Color(.83f,.32f,.11f) };
            var dark = new Material(basis) { color = new Color(.14f,.18f,.24f) };
            var skin = new Material(basis) { color = new Color(.78f,.56f,.40f) };
            var black=new Material(basis) {color=new Color(.065f,.069f,.083f)};
            var trim=new Material(basis) {color=new Color(.75f,.765f,.69f)};
            Part(model,PrimitiveType.Capsule,new Vector3(0,1.21f,0),new Vector3(.49f,.389f,.3f),jacket);
            Part(model,PrimitiveType.Sphere,new Vector3(0,1.36f,0),new Vector3(.55f,.34f,.315f),jacket);
            Part(model,PrimitiveType.Sphere,new Vector3(0,.925f,0),new Vector3(.43f,.29f,.30f),dark);
            Part(model,PrimitiveType.Capsule,new Vector3(0,1.54f,0),new Vector3(.156f,.136f,.15f),skin);
            Part(model,PrimitiveType.Sphere,new Vector3(0,1.676f,.027f),new Vector3(.245f,.30f,.267f),skin);
            Part(model,PrimitiveType.Sphere,new Vector3(0,1.71f,-.027f),new Vector3(.259f,.233f,.209f),black);
            Part(model,PrimitiveType.Sphere,new Vector3(0,1.774f,.025f),new Vector3(.28f,.159f,.30f),dark);
            Part(model,PrimitiveType.Sphere,new Vector3(0,1.738f,.17f),new Vector3(.27f,.034f,.24f),dark);
            Part(model,PrimitiveType.Sphere,new Vector3(0,1.459f,-.123f),new Vector3(.385f,.14f,.22f),jacket);
            Part(model,PrimitiveType.Capsule,new Vector3(0,1.23f,-.192f),new Vector3(.351f,.25f,.215f),black);
            Part(model,PrimitiveType.Cube,new Vector3(0,1.155f,-.272f),new Vector3(.277f,.184f,.09f),dark);
            Part(model,PrimitiveType.Cube,new Vector3(0,1.215f,-.32f),new Vector3(.224f,.016f,.012f),trim);
            for(int i=-1;i<=1;i+=2)
            {
                Part(model,PrimitiveType.Capsule,new Vector3(i*.185f,1.29f,-.11f),new Vector3(.055f,.235f,.077f),black);
                var hip=Joint(model,i*.107f,.914f);
                Part(hip,PrimitiveType.Capsule,new Vector3(0,-.214f,0),new Vector3(.204f,.282f,.22f),dark);
                var knee=Joint(hip,0,-.431f);
                Part(knee,PrimitiveType.Capsule,new Vector3(0,-.198f,0),new Vector3(.154f,.239f,.161f),dark);
                Part(knee,PrimitiveType.Sphere,new Vector3(0,-.402f,.049f),new Vector3(.176f,.15f,.314f),black);
                Part(knee,PrimitiveType.Sphere,new Vector3(0,-.455f,.049f),new Vector3(.178f,.058f,.317f),trim);
                var arm=Joint(model,i*.263f,1.424f);
                Part(arm,PrimitiveType.Capsule,new Vector3(0,-.13f,0),new Vector3(.145f,.218f,.16f),jacket);
                var elbow=Joint(arm,0,-.284f);
                Part(elbow,PrimitiveType.Capsule,new Vector3(0,-.135f,0),new Vector3(.128f,.185f,.13f),jacket);
                Part(elbow,PrimitiveType.Sphere,new Vector3(0,-.308f,0),new Vector3(.094f,.161f,.112f),skin);
                if(i<0){leftLeg=hip;shinL=knee;leftArm=arm;foreL=elbow;}
                else {rightLeg=hip;shinR=knee;rightArm=arm;foreR=elbow;}
            }
        }

        static Transform Joint(Transform parent,float x,float y)
        {
            var j=new GameObject("Joint").transform;
            j.SetParent(parent,false); j.localPosition=new Vector3(x,y,0);
            return j;
        }

        private static void Part(Transform parent, PrimitiveType type, Vector3 pos, Vector3 scale, Material mat)
        {
            var part = GameObject.CreatePrimitive(type);
            part.layer = VisualLayer;
            var col = part.GetComponent<Collider>();
            col.enabled = false;
            Destroy(col);
            part.transform.SetParent(parent,false);
            part.transform.localPosition = pos;
            part.transform.localScale = scale;
            part.GetComponent<Renderer>().sharedMaterial = mat;
        }

        public void Teleport(PointOfInterest point)
        {
            previousSafe = new Vector3(point.x,district.Height(point.x,point.z)+point.lift+.26f,point.z);
            MoveTo(previousSafe);
            yaw=point.yaw;
            model.rotation=Quaternion.Euler(0,yaw,0);
            pitch=14;
            Follow();
        }

        private void MoveTo(Vector3 pos)
        {
            body.enabled=false;
            transform.position=pos;
            body.enabled=true;
            vertical=jumpBuffer=grace=0;
            velocity=Vector3.zero;
        }

        public void Tick()
        {
            yaw += Input.GetAxisRaw("Mouse X")*2.7f;
            pitch = Mathf.Clamp(pitch-Input.GetAxisRaw("Mouse Y")*2.1f,-18f,65f);
            float x=(Input.GetKey(KeyCode.D)?1:0)-(Input.GetKey(KeyCode.A)?1:0);
            float z=(Input.GetKey(KeyCode.W)?1:0)-(Input.GetKey(KeyCode.S)?1:0);
            Step(x,z,Input.GetKey(KeyCode.LeftShift),Input.GetKeyDown(KeyCode.Space),Mathf.Min(.06f,Time.deltaTime));
        }

        public void Step(float x,float z,bool sprint,bool jump,float dt)
        {
            Vector3 direction=Quaternion.Euler(0,yaw,0)*Vector3.ClampMagnitude(new Vector3(x,0,z),1);
            float maxSpeed=sprint?6.6f:2.25f;
            float acceleration=body.isGrounded?(direction.sqrMagnitude>.01f?12:17):3.5f;
            velocity=Vector3.MoveTowards(velocity,direction*maxSpeed,dt*acceleration);
            jumpBuffer=jump?.14f:jumpBuffer-dt;
            grace=body.isGrounded && vertical<=0?.09f:grace-dt;
            if (velocity.sqrMagnitude>.03f)
                model.rotation=Quaternion.RotateTowards(model.rotation,Quaternion.LookRotation(velocity),dt*490);
            if (body.isGrounded && vertical<=0)
            {
                vertical=-1.6f;
                if (Physics.Raycast(transform.position+Vector3.up*.25f,
                        Vector3.down,.5f,1)) previousSafe=transform.position;
            }
            if(jumpBuffer>0 && grace>0) { vertical=6.1f; jumpBuffer=grace=0; }
            vertical-=20*dt;
            var flags=body.Move((velocity+Vector3.up*vertical)*dt);
            if((flags&CollisionFlags.Above)!=0)vertical=Mathf.Min(vertical,0);
            if (transform.position.y<previousSafe.y-1.6f) MoveTo(previousSafe+Vector3.up*.18f);
            float speed=Vector3.ProjectOnPlane(body.velocity,Vector3.up).magnitude;
            stride+=dt*Mathf.Min(17,speed*2.7f+3);
            float weight=Mathf.Clamp01(speed*.58f);
            float angle=body.isGrounded ? Mathf.Sin(stride)*weight*(23+speed*2.8f) : 18;
            model.localPosition=Vector3.up*(body.isGrounded?.035f*Mathf.Abs(Mathf.Cos(stride))*weight:0);
            leftLeg.localRotation=rightArm.localRotation=Quaternion.Euler(angle,0,0);
            rightLeg.localRotation=leftArm.localRotation=Quaternion.Euler(-angle,0,0);
            float flex=body.isGrounded?weight*43:43;
            shinL.localRotation=Quaternion.Euler(flex*Mathf.Max(0,Mathf.Cos(stride)),0,0);
            shinR.localRotation=Quaternion.Euler(flex*Mathf.Max(0,-Mathf.Cos(stride)),0,0);
            foreL.localRotation=foreR.localRotation=Quaternion.Euler(-14-Mathf.Min(1,speed/6)*51,0,0);
            Follow();
        }

        private void Follow()
        {
            var look=Quaternion.Euler(pitch,yaw,0);
            var anchor=transform.position+Vector3.up*1.53f;
            var away=look*Vector3.back;
            float distance=4.4f;
            RaycastHit hit;
            if (Physics.SphereCast(anchor,.19f,away,out hit,distance,1))
                distance=Mathf.Max(.22f,hit.distance-.12f);
            view.transform.SetPositionAndRotation(anchor+away*distance,look);
        }
    }
}
