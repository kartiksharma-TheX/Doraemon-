# Sources of lod-hlod

Where the rules and numbers in `SKILL.md` come from. Read only to check or update one.

- Unreal Engine documentation, "Static Mesh Automatic LOD Generation", "Hierarchical Level of
  Detail" (World Partition HLOD) and "Nanite Virtualized Geometry".
- Unity manual, "LOD Group".
- Godot documentation, "Mesh level of detail (LOD)" and "Visibility ranges (HLOD)".
- meshoptimizer: https://github.com/zeux/meshoptimizer
- Kayvon Fatahalian et al., "Reducing Shading on GPUs using Quad-Fragment Merging", SIGGRAPH
  2010 (quad shading cost of small triangles).
- Last verified: 2026-12-19. `lod_check.py` is tested on fixtures.
