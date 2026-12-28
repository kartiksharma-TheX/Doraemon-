"""Compiles the game and its editor tests without Unity. Started by compile.sh."""
import glob, os, sys
import clr_loader, pythonnet

net = os.environ["OFFLINE_NET"]
pythonnet.set_runtime(clr_loader.get_coreclr(dotnet_root=net + "/dotnetcore2/bin", runtime_config=net + "/rc.json"))
import clr
for name in ("Microsoft.CodeAnalysis", "Microsoft.CodeAnalysis.CSharp"):
    clr.AddReference(f"{net}/{name}.dll")
from System import Array, Object, String
from System.Collections.Generic import List
from System.IO import FileMode, FileStream
from System.Reflection import AssemblyName
from Microsoft.CodeAnalysis import DiagnosticSeverity, MetadataReference, OutputKind, SyntaxTree
from Microsoft.CodeAnalysis.CSharp import CSharpCompilation, CSharpCompilationOptions, CSharpParseOptions, CSharpSyntaxTree, LanguageVersion

root = "Assets/_Project/"
tests = glob.glob(root + "Tests/EditMode/*.cs") + glob.glob(root + "Tests/PlayMode/*.cs")
groups = {
    "Core": (glob.glob(root + "Scripts/Core/*.cs"), []),
    "Game": (glob.glob(root + "Scripts/Game/*.cs"), ["Core"]),
    "Urp": (glob.glob(root + "Scripts/Urp/*.cs"), ["Core", "Game"]),
    "Hdrp": (glob.glob(root + "Scripts/Hdrp/*.cs"), ["Core", "Game"]),
    "Editor": (glob.glob(root + "Scripts/Editor/*.cs"), ["Core", "Game", "Urp", "Hdrp"]),
    "Tests": (tests, ["Core", "Game", "Editor"]),
}
how = CSharpParseOptions.Default.WithLanguageVersion(LanguageVersion.Latest)
refs = List[MetadataReference]()
for f in glob.glob(net + "/dotnetcore2/bin/shared/Microsoft.NETCore.App/*/*.dll"):
    try:
        AssemblyName.GetAssemblyName(f); refs.Add(MetadataReference.CreateFromFile(f))
    except Exception:  # not a .NET file
        pass

def parse(path):
    return CSharpSyntaxTree.ParseText(open(path, encoding="utf-8-sig").read(), how, path)

made = {}
def emit(name, files, needs, standins=()):
    trees = List[SyntaxTree]()
    for tree in standins: trees.Add(tree)
    for f in files: trees.Add(parse(f))
    references = List[MetadataReference](refs)
    for n in needs: references.Add(made[n])
    out = net + "/compile-" + name + ".dll"
    stream = FileStream(out, FileMode.Create)
    built = CSharpCompilation.Create("Nightpost." + name, trees, references, CSharpCompilationOptions(OutputKind.DynamicallyLinkedLibrary)).Emit(stream)
    stream.Close()
    errors = [d for d in built.Diagnostics if d.Severity == DiagnosticSeverity.Error]
    print(f"{name}: {len(files) + len(standins)} files, {len(errors)} errors")
    for d in errors:
        print("   ", str(d).replace("Assets/_Project/", "").replace("Tools/OfflineCheck/", ""))
    if errors: return len(errors), None
    reference = MetadataReference.CreateFromFile(out)
    made[name] = reference
    return 0, reference

bad = 0
standins = [parse("Tools/OfflineCheck/Unity.cs"), parse("Tools/OfflineCheck/UnityExtra.cs"), parse("Tools/OfflineCheck/UnityEditorExtra.cs"), parse("Tools/OfflineCheck/NUnit.cs")]
count, _ = emit("Stubs", [], [], standins)
bad += count
if not count:
    for name, (files, needs) in groups.items():
        if any(n not in made for n in needs):
            print(f"{name}: skipped; a dependency did not compile")
            bad += 1
            continue
        files = [f for f in sorted(files) if not f.endswith(".off")]
        count, _ = emit(name, files, ["Stubs"] + needs)
        bad += count
print("COMPILE OK" if not bad else f"COMPILE FAILED: {bad} errors")
sys.exit(1 if bad else 0)
