"""Compiles Scripts/Core, the tests and this folder with Roslyn, then runs them. Started by run.sh."""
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
from System.Reflection import Assembly, AssemblyName
from Microsoft.CodeAnalysis import DiagnosticSeverity, MetadataReference, OutputKind, SyntaxTree
from Microsoft.CodeAnalysis.CSharp import CSharpCompilation, CSharpCompilationOptions, CSharpParseOptions, CSharpSyntaxTree, LanguageVersion

root = "Assets/_Project/"
files = glob.glob(root + "Scripts/Core/*.cs") + glob.glob(root + "Tests/EditMode/*.cs") + glob.glob("Tools/OfflineCheck/*.cs")
how, trees, refs = CSharpParseOptions.Default.WithLanguageVersion(LanguageVersion.CSharp8), List[SyntaxTree](), List[MetadataReference]()
for f in sorted(files):
    code = open(f, encoding="utf-8-sig").read()
    if f.startswith("Tools/OfflineCheck/") or "using UnityEngine" not in code:  # stand-ins always compile; engine tests are left to Unity
        trees.Add(CSharpSyntaxTree.ParseText(code, how, f))
for f in glob.glob(net + "/dotnetcore2/bin/shared/Microsoft.NETCore.App/*/*.dll"):
    try:
        AssemblyName.GetAssemblyName(f); refs.Add(MetadataReference.CreateFromFile(f))
    except Exception:  # not a .NET file
        pass
out = net + "/check.dll"
stream = FileStream(out, FileMode.Create)
built = CSharpCompilation.Create("check", trees, refs, CSharpCompilationOptions(OutputKind.ConsoleApplication)).Emit(stream)
stream.Close()
if not built.Success:
    sys.exit("\n".join(str(d) for d in built.Diagnostics if d.Severity == DiagnosticSeverity.Error))
sys.exit(Assembly.LoadFrom(out).EntryPoint.Invoke(None, Array[Object]([Array[String]([root + "Resources/Data"] + sys.argv[1:])])))
