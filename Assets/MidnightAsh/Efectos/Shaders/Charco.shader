// Charco de sombra en el suelo: disco oscuro de borde irregular que respira, con un filo violeta. Mezcla alfa.
Shader "MidnightAsh/Charco"
{
    Properties
    {
        _Color ("Sombra", Color) = (0.02, 0.015, 0.04, 0.92)
        _ColorBorde ("Filo", Color) = (0.6, 0.42, 1, 1)
        _Ruido ("Ruido", 2D) = "gray" {}
        _Aparicion ("Aparición (0-1)", Range(0, 1)) = 1
        _Aviso ("Aviso (pulso del filo)", Range(0, 1)) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent-5" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Blend SrcAlpha OneMinusSrcAlpha
        ZWrite Off Cull Off Lighting Off
        Offset -1, -1
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color, _ColorBorde; sampler2D _Ruido; float _Aparicion, _Aviso;
            struct appdata { float4 vertex : POSITION; float2 uv : TEXCOORD0; };
            struct v2f { float4 pos : SV_POSITION; float2 uv : TEXCOORD0; };
            v2f vert (appdata v) { v2f o; o.pos = UnityObjectToClipPos(v.vertex); o.uv = v.uv; return o; }
            fixed4 frag (v2f i) : SV_Target
            {
                float2 p = i.uv * 2 - 1; float r = length(p); float ang = atan2(p.y, p.x);
                float t = _Time.y;
                float borde = 0.62 + 0.12 * tex2D(_Ruido, float2(ang * 0.32 + t * 0.03, t * 0.05)).r + 0.04 * sin(ang * 7 + t * 2);
                borde *= _Aparicion;
                float dentro = smoothstep(borde, borde - 0.12, r);
                float filo = smoothstep(0.1, 0, abs(r - borde + 0.03)) * (0.35 + 0.65 * _Aviso * (0.5 + 0.5 * sin(t * 14)));
                fixed4 c = _Color; c.a *= dentro;
                c.rgb = lerp(c.rgb, _ColorBorde.rgb * 1.8, filo);
                c.a = max(c.a, filo * _ColorBorde.a);
                return c;
            }
            ENDCG
        }
    }
}
