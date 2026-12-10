// Barrera del elfo: una piel de energía ceñida al cuerpo (la malla del personaje dibujada otra vez, hinchada unos
// centímetros por su normal). Borde de Fresnel nítido, corrientes que suben por el cuerpo, chispas doradas que parpadean,
// onda que se abre desde el punto del golpe y aparición/disolución de abajo arriba con un frente brillante.
// Aditiva (luz), sin escribir profundidad. EfectosCombatiente le pasa _Centro (los pies), la aparición y el impacto.
Shader "MidnightAsh/Barrera"
{
    Properties
    {
        _Color ("Color", Color) = (0.45, 0.8, 1, 1)
        _ColorBorde ("Color del borde", Color) = (1, 0.93, 0.75, 1)
        _Ruido ("Ruido", 2D) = "gray" {}
        _Grosor ("Grosor de la piel (m)", Float) = 0.022
        _Fresnel ("Potencia del borde", Range(0.5, 8)) = 2.8
        _Intensidad ("Intensidad", Float) = 1.25
        _Alto ("Alto del personaje (m)", Float) = 1.85
        _Aparicion ("Aparición (0-1)", Range(0, 1)) = 1
        _Centro ("Pies del personaje (mundo)", Vector) = (0, 0, 0, 0)
        _ImpactoPos ("Punto de impacto (mundo)", Vector) = (0, -100, 0, 0)
        _ImpactoTiempo ("Tiempo desde el impacto", Float) = 10
        _Pulso ("Pulso", Float) = 0
    }
    SubShader
    {
        Tags { "Queue"="Transparent+10" "RenderType"="Transparent" "IgnoreProjector"="True" }
        Blend One One
        ZWrite Off Cull Back Lighting Off
        Pass
        {
            CGPROGRAM
            #pragma vertex vert
            #pragma fragment frag
            #include "UnityCG.cginc"
            fixed4 _Color, _ColorBorde; sampler2D _Ruido;
            float _Grosor, _Fresnel, _Intensidad, _Alto, _Aparicion, _ImpactoTiempo, _Pulso; float4 _Centro, _ImpactoPos;
            struct appdata { float4 vertex : POSITION; float3 normal : NORMAL; };
            struct v2f { float4 pos : SV_POSITION; float3 n : TEXCOORD0; float3 w : TEXCOORD1; };

            float Onda(float3 w) { float d = distance(w, _ImpactoPos.xyz); return saturate(1 - abs(d - _ImpactoTiempo * 2.4) * 9) * saturate(1 - _ImpactoTiempo * 1.6); }

            v2f vert (appdata v)
            {
                v2f o;
                float3 w = mul(unity_ObjectToWorld, v.vertex).xyz;
                float3 n = UnityObjectToWorldNormal(v.normal);
                // la piel respira y se abomba donde pega el golpe
                float g = _Grosor * (1 + 0.18 * sin(_Time.y * 5 + w.y * 9) + 0.8 * _Pulso + 1.5 * Onda(w));
                w += n * g;
                o.pos = mul(UNITY_MATRIX_VP, float4(w, 1)); o.n = n; o.w = w;
                return o;
            }

            fixed4 frag (v2f i) : SV_Target
            {
                float3 vista = normalize(_WorldSpaceCameraPos - i.w);
                float3 n = normalize(i.n);
                float fres = pow(1 - saturate(dot(n, vista)), _Fresnel);
                float t = _Time.y;
                // coordenadas cilíndricas alrededor del personaje: las corrientes suben pegadas al cuerpo
                float3 r = i.w - _Centro.xyz;
                float ang = atan2(r.x, r.z) * 0.15915;
                float alto = r.y / _Alto;
                float flujo = tex2D(_Ruido, float2(ang * 3, alto * 0.9 - t * 0.55)).r;
                float flujo2 = tex2D(_Ruido, float2(ang * 7 + 0.3, alto * 2.2 - t * 1.1)).r;
                float vetas = smoothstep(0.58, 0.82, flujo * 0.65 + flujo2 * 0.5);
                float chispas = smoothstep(0.86, 0.97, tex2D(_Ruido, float2(ang * 17, alto * 9 - t * 0.3)).r) * (0.5 + 0.5 * sin(t * 13 + ang * 40));
                float onda = Onda(i.w);
                // aparece de los pies a la cabeza con un frente brillante y se retira igual
                float corte = _Aparicion * 1.2 - 0.08 + (flujo - 0.5) * 0.12;
                clip(corte - alto);
                float frente = saturate(1 - (corte - alto) * 14);
                // casi todo el brillo en el contorno: el personaje se sigue viendo por dentro (no queda escarchado)
                float3 col = _Color.rgb * (0.015 + fres * 1.3 + vetas * (0.12 + fres) * 0.45) + _ColorBorde.rgb * (fres * fres * 1.1 + frente * 1.8 + onda * 1.6 + chispas * 0.9);
                return fixed4(col * _Intensidad * (1 + _Pulso), 1);
            }
            ENDCG
        }
    }
}
