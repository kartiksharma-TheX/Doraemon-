using UnityEngine;

namespace Nightpost.Game
{
    /// <summary>The stars, as a cube map both skies share. Made in code: it is only points of light.</summary>
    public static class StarField
    {
        const int Size = 512, Count = 2600;
        static Cubemap map;

        public static Cubemap Map => map != null ? map : map = Make();

        static Cubemap Make()
        {
            var faces = new Color32[6][];
            for (int f = 0; f < 6; f++) faces[f] = new Color32[Size * Size];
            var rng = new System.Random(2240);
            for (int i = 0; i < Count; i++)
            {
                // Even over the sphere, with a thicker band for the Milky Way.
                float y = (float)rng.NextDouble() * 2 - 1, a = (float)rng.NextDouble() * Mathf.PI * 2, r = Mathf.Sqrt(1 - y * y);
                if (i % 3 == 0) y *= 0.16f;
                var d = Quaternion.Euler(58, 20, 0) * new Vector3(r * Mathf.Cos(a), y, r * Mathf.Sin(a)).normalized;
                float bright = Mathf.Pow((float)rng.NextDouble(), 5) * 0.92f + 0.08f, warm = (float)rng.NextDouble();
                var colour = Color.Lerp(new Color(0.72f, 0.82f, 1), new Color(1, 0.86f, 0.7f), warm) * bright;
                Put(faces, d, colour, bright > 0.6f);
            }
            var cube = new Cubemap(Size, TextureFormat.RGBA32, true, true) { name = "Stars", wrapMode = TextureWrapMode.Clamp, filterMode = FilterMode.Bilinear };
            for (int f = 0; f < 6; f++) cube.SetPixelData(faces[f], 0, (CubemapFace)f);
            cube.Apply(true, true);
            return cube;
        }

        static void Put(Color32[][] faces, Vector3 d, Color c, bool big)
        {
            float x = Mathf.Abs(d.x), y = Mathf.Abs(d.y), z = Mathf.Abs(d.z);
            int face; float u, v, m;
            if (x >= y && x >= z) { face = d.x > 0 ? 0 : 1; m = x; u = d.x > 0 ? -d.z : d.z; v = -d.y; }
            else if (y >= z) { face = d.y > 0 ? 2 : 3; m = y; u = d.x; v = d.y > 0 ? d.z : -d.z; }
            else { face = d.z > 0 ? 4 : 5; m = z; u = d.z > 0 ? d.x : -d.x; v = -d.y; }
            int px = Mathf.Clamp((int)((u / m * 0.5f + 0.5f) * Size), 1, Size - 2), py = Mathf.Clamp((int)((v / m * 0.5f + 0.5f) * Size), 1, Size - 2);
            faces[face][py * Size + px] = c;
            if (!big) return;
            Color32 dim = c * 0.35f;
            faces[face][py * Size + px + 1] = dim; faces[face][py * Size + px - 1] = dim; faces[face][(py + 1) * Size + px] = dim; faces[face][(py - 1) * Size + px] = dim;
        }
    }
}
