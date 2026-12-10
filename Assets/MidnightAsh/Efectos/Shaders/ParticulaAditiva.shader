// Partícula aditiva (chispas, brillos, fuego, luz): textura × color del vértice × intensidad. Sin escribir profundidad.
Shader "MidnightAsh/ParticulaAditiva"
{
    Properties
    {
        _MainTex ("Textura", 2D) = "white" {}
        _Color ("Color", Color) = (1, 1, 1, 1)
        _Intensidad ("Intensidad", Float) = 1.5
        _Suavizado ("Fundido junto a superficies", Float) = 0.6
    }
    SubShader
    {
        Tags { "Queue"="Transparent" "RenderType"="Transparent" "IgnoreProjector"="True" "PreviewType"="Plane" }
        Blend SrcAlpha One
        ZWrite Off Cull Off Lighting Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #pragma multi_compile_fog
            #pragma multi_compile_particles
            #include "UnityCG.cginc"
            sampler2D _MainTex; float4 _MainTex_ST; fixed4 _Color; float _Intensidad, _Suavizado;
            UNITY_DECLARE_DEPTH_TEXTURE(_CameraDepthTexture);
            struct appdata { float4 vertex : POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; float4 color : COLOR; float2 uv : TEXCOORD0; UNITY_FOG_COORDS(1)
                         #ifdef SOFTPARTICLES_ON
                         float4 proj : TEXCOORD2;
                         #endif
                       };
            v2f vert (appdata v)
            {
                v2f o; o.pos = UnityObjectToClipPos(v.vertex); o.color = v.color; o.uv = TRANSFORM_TEX(v.uv, _MainTex);
                #ifdef SOFTPARTICLES_ON
                o.proj = ComputeScreenPos(o.pos); COMPUTE_EYEDEPTH(o.proj.z);
                #endif
                UNITY_TRANSFER_FOG(o, o.pos); return o;
            }
            fixed4 frag (v2f i) : SV_Target
            {
                fixed4 c = tex2D(_MainTex, i.uv) * i.color * _Color;
                c.rgb *= _Intensidad;
                #ifdef SOFTPARTICLES_ON
                float escena = LinearEyeDepth(SAMPLE_DEPTH_TEXTURE_PROJ(_CameraDepthTexture, UNITY_PROJ_COORD(i.proj)));
                c.a *= saturate(_Suavizado * (escena - i.proj.z));
                #endif
                UNITY_APPLY_FOG_COLOR(i.fogCoord, c, fixed4(0,0,0,0));
                return c;
            }
            ENDCG
        }
    }
}
