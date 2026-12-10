using System;
using System.Collections.Generic;
using System.IO;
using UnityEngine;

namespace MidnightAsh
{
    /// <summary>Partida guardada al empezar cada descanso entre oleadas (JSON en persistentDataPath): oleada, ceniza, armas y
    /// sus niveles, y lo que lleva equipado. El archivo lo puede editar cualquiera: al cargar se acotan todos los valores y
    /// se ignoran las armas que no están en el catálogo.</summary>
    public static class Guardado
    {
        [Serializable]
        public class Datos
        {
            public int oleada = 1, ceniza, total;
            public List<string> armas = new(); public List<int> niveles = new();
            public string empunada, magica, fecha;
        }

        static string ruta;
        /// <summary>Dónde se guarda (las pruebas usan un archivo temporal para no tocar la partida del jugador).</summary>
        public static string Ruta { get => ruta ??= Path.Combine(Application.persistentDataPath, "partida.json"); set => ruta = value; }
        public static bool Existe => File.Exists(Ruta);

        public static Datos Leer()
        {
            try { return Existe ? JsonUtility.FromJson<Datos>(File.ReadAllText(Ruta)) : null; }
            catch (Exception e) { Debug.LogWarning($"Midnight Ash: la partida guardada no se pudo leer ({e.Message})"); return null; }
        }

        public static void Borrar() { if (Existe) File.Delete(Ruta); }

        public static void Guardar(ModoOleadas m)
        {
            var ars = m.jugador.GetComponent<Arsenal>(); var bolsa = m.jugador.GetComponent<Bolsa>();
            var d = new Datos
            {
                oleada = m.Numero, ceniza = bolsa ? bolsa.Ceniza : 0, total = bolsa ? bolsa.Total : 0,
                empunada = ars && ars.Empunada ? ars.Empunada.name : null, magica = ars && ars.Magica ? ars.Magica.name : null,
                fecha = DateTime.Now.ToString("dd/MM HH:mm"),
            };
            if (ars) foreach (var p in ars.Poseidas) if (p.arma) { d.armas.Add(p.arma.name); d.niveles.Add(p.nivel); }
            try { File.WriteAllText(Ruta, JsonUtility.ToJson(d)); }
            catch (Exception e) { Debug.LogWarning($"Midnight Ash: no se pudo guardar la partida ({e.Message})"); }
        }

        /// <summary>Devuelve la partida al punto guardado (el modo ya debe haber arrancado).</summary>
        public static void Aplicar(ModoOleadas m, Datos d)
        {
            if (d == null) return;
            var ars = m.jugador.GetComponent<Arsenal>(); var bolsa = m.jugador.GetComponent<Bolsa>();
            m.FijarOleada(Mathf.Clamp(d.oleada, 1, 999));
            if (bolsa) bolsa.Fijar(Mathf.Clamp(d.ceniza, 0, 1_000_000), Mathf.Clamp(d.total, 0, 10_000_000));
            if (!ars || !m.tienda) return;
            Arma Buscar(string n) => string.IsNullOrEmpty(n) ? null : m.tienda.catalogo.Find(a => a && a.name == n);
            for (int i = 0; i < d.armas.Count && i < d.niveles.Count; i++) { var a = Buscar(d.armas[i]); if (a) ars.Restaurar(a, d.niveles[i]); }
            var e = Buscar(d.empunada); if (e) ars.Equipar(e);
            var g = Buscar(d.magica); if (g) ars.Equipar(g);
        }
    }
}
