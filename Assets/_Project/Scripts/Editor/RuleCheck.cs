using System;
using System.Collections.Generic;
using UnityEditor.Build;
using UnityEditor.TestTools.TestRunner.Api;
using UnityEngine;

namespace Nightpost.EditorTools
{
    /// <summary>Runs the edit mode tests just before a build, on the same Unity seat. A failing rule stops the build.</summary>
    static class RuleCheck
    {
        sealed class Results : ICallbacks
        {
            public int Passed;
            public readonly List<string> Failed = new List<string>();

            public void RunStarted(ITestAdaptor tests) { }
            public void RunFinished(ITestResultAdaptor result) { }
            public void TestStarted(ITestAdaptor test) { }
            public void TestFinished(ITestResultAdaptor r)
            {
                if (r.HasChildren) return;
                if (r.TestStatus == TestStatus.Passed) Passed++;
                else if (r.TestStatus == TestStatus.Failed) Failed.Add(r.FullName + ": " + r.Message);
            }
        }

        /// <summary>Returns a short line for the build report.</summary>
        public static string Run()
        {
            var results = new Results();
            try
            {
                var api = ScriptableObject.CreateInstance<TestRunnerApi>();
                api.RegisterCallbacks(results);
                api.Execute(new ExecutionSettings(new Filter { testMode = TestMode.EditMode, assemblyNames = new[] { "Nightpost.Tests.EditMode" } }) { runSynchronously = true });
                api.UnregisterCallbacks(results);
            }
            catch (Exception e) { Debug.LogException(e); return "tests did not run: " + e.Message; }
            if (results.Failed.Count > 0) throw new BuildFailedException(results.Failed.Count + " tests failed:\n" + string.Join("\n", results.Failed));
            return results.Passed + " tests passed";
        }
    }
}
