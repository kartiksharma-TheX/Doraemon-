// Additional compile-only Unity API shapes. This file is never part of the Unity project.
#pragma warning disable CS0067, CS0649, CS0169, CS0414, CS0108, CS0114, CS8632
using System;
using System.Collections;
using System.Collections.Generic;
using UnityEngine;

namespace UnityEngine
{
    public enum RuntimeInitializeLoadType { AfterSceneLoad, BeforeSceneLoad, AfterAssembliesLoaded, SubsystemRegistration }
    public class RuntimeInitializeOnLoadMethodAttribute : Attribute { public RuntimeInitializeOnLoadMethodAttribute() { } public RuntimeInitializeOnLoadMethodAttribute(RuntimeInitializeLoadType t) { } }
    public class TerrainLayer : ScriptableObject { public Texture2D diffuseTexture, normalMap, maskMap, normalMapTexture, maskMapTexture; public Vector2 tileSize, tileOffset; public Vector4 diffuseRemapMax, maskMapRemapMax; public float metallic, smoothness; }
    public struct Vector2Int { public int x, y; public Vector2Int(int x, int y) { this.x = x; this.y = y; } }
    public enum WrapMode { Once, Loop, PingPong, ClampForever, Clamp }
    public class AnimationClip : Object { public float length; public void SampleAnimation(GameObject go, float time) { } }
    public class AnimationState : Object { public AnimationClip clip; public float speed, time, weight, normalizedTime; public bool enabled; public WrapMode wrapMode; }
    public class Animation : Behaviour, IEnumerable<AnimationState>
    {
        public bool playAutomatically;
        public void Stop() { } public void Sample() { } public void Play(string n) { } public void CrossFade(string n, float t) { }
        public IEnumerator<AnimationState> GetEnumerator() => new List<AnimationState>().GetEnumerator();
        IEnumerator IEnumerable.GetEnumerator() => GetEnumerator();
    }
    public struct LOD { public float screenRelativeTransitionHeight; public Renderer[] renderers; public LOD(float h, Renderer[] r) { screenRelativeTransitionHeight = h; renderers = r; } }
    public class LODGroup : Behaviour { public float size; public void SetLODs(LOD[] l) { } public void RecalculateBounds() { } }
    public static class Handheld { public static void Vibrate() { } }
    public class AndroidJavaObject : IDisposable
    {
        public AndroidJavaObject() { } public AndroidJavaObject(string n, params object[] a) { }
        public T Call<T>(string n, params object[] a) => default;
        public void Dispose() { }
    }
    public class AndroidJavaClass : AndroidJavaObject { public AndroidJavaClass(string n) : base(n) { } public T GetStatic<T>(string n) => default; }
    public enum CursorLockMode { None, Locked, Confined }
    public static class Cursor { public static bool visible; public static CursorLockMode lockState; }
    public class MissingReferenceException : Exception { public MissingReferenceException() { } public MissingReferenceException(string m) : base(m) { } }
    public struct PropertyName { public PropertyName(string n) { } }
    public struct ExposedReference<T> where T : Object { public PropertyName exposedName; }

    public class TerrainData : Object
    {
        public int heightmapResolution, alphamapResolution; public Vector3 size; public TerrainLayer[] terrainLayers;
        public void SetHeights(int x, int y, float[,] heights) { } public void SetAlphamaps(int x, int y, float[,] heights) { }
        public void SetAlphamaps(int x, int y, float[,,] heights) { }
    }
    public class Terrain : Behaviour { public Material materialTemplate; public bool drawInstanced; public float heightmapPixelError; public static GameObject CreateTerrainGameObject(TerrainData data) => new GameObject(); }
    public class TerrainCollider : Collider { public TerrainData terrainData; }

    public enum ParticleSystemSimulationSpace { Local, World, Custom }
    public enum ParticleSystemShapeType { Sphere, SphereEdited, Hemisphere, HemisphereEdited, Cone, Box, Mesh, Circle, CircleEdited, Single, ConeEdited }
    public enum ParticleSystemRenderMode { Billboard, Stretch, HorizontalBillboard, VerticalBillboard, Mesh }
    public class ParticleSystem : Component
    {
        public struct MinMaxCurve { public MinMaxCurve(float a) { } public MinMaxCurve(float a, float b) { } public static implicit operator MinMaxCurve(float value) => new MinMaxCurve(value); }
        public class MainModule { public ParticleSystemSimulationSpace simulationSpace; public float startLifetime, startSpeed, gravityModifier; public int maxParticles; public MinMaxCurve startSize, startRotationX, startRotationY, startRotationZ; public bool startRotation3D; }
        public class EmissionModule { public MinMaxCurve rateOverTime; }
        public class ShapeModule { public ParticleSystemShapeType shapeType; public Vector3 scale; }
        public class VelocityOverLifetimeModule { public bool enabled; public ParticleSystemSimulationSpace space; public MinMaxCurve x, y, z; }
        public class RotationOverLifetimeModule { public bool enabled, separateAxes; public MinMaxCurve x, y, z; }
        public MainModule main = new MainModule(); public EmissionModule emission = new EmissionModule(); public ShapeModule shape = new ShapeModule(); public VelocityOverLifetimeModule velocityOverLifetime = new VelocityOverLifetimeModule(); public RotationOverLifetimeModule rotationOverLifetime = new RotationOverLifetimeModule();
        public void Stop() { } public void Play() { }
    }
    public class ParticleSystemRenderer : Renderer { public ParticleSystemRenderMode renderMode; public Mesh mesh; public bool enableGPUInstancing; }
}

namespace UnityEngine.Rendering
{
    public static class ScalableBufferManager { public static void ResizeBuffers(float widthScale, float heightScale) { } }
}

namespace UnityEngine.UIElements
{
    public enum Position { Relative, Absolute }
    public enum Align { Auto, FlexStart, Center, FlexEnd, Stretch }
    public enum Justify { FlexStart, Center, FlexEnd, SpaceBetween, SpaceAround, SpaceEvenly }
    public enum DisplayStyle { Flex, None }
    public enum WhiteSpace { Normal, Nowrap }
    public enum FlexDirection { Column, ColumnReverse, Row, RowReverse }
    public enum PickingMode { Position, Ignore }
    public enum StyleKeyword { Undefined, Null, Auto, None, Initial }
    public enum Wrap { NoWrap, Wrap }
    public enum PanelScaleMode { ConstantPixelSize, ScaleWithScreenSize, ScaleWithScreenSizeFallback }
    public struct Length { public static Length Percent(float p) => new Length(); }
    public struct TextShadow { public Vector2 offset; public float blurRadius; public Color color; }
    public class EventBase { public object currentTarget; public VisualElement target; public void StopPropagation() { } }
    public class GeometryChangedEvent : EventBase { }
    public class PointerDownEvent : EventBase { public Vector2 position; public int pointerId; }
    public class PointerMoveEvent : EventBase { public Vector2 position; public int pointerId; }
    public class PointerUpEvent : EventBase { public Vector2 position; public int pointerId; }
    public class PointerCancelEvent : EventBase { public Vector2 position; public int pointerId; }
    public class PointerEnterEvent : EventBase { }
    public class PointerLeaveEvent : EventBase { }
    public class FocusInEvent : EventBase { }
    public class FocusOutEvent : EventBase { }
    public class NavigationSubmitEvent : EventBase, IDisposable
    {
        public static NavigationSubmitEvent GetPooled() => new NavigationSubmitEvent();
        public void Dispose() { }
    }
    public class ChangeEvent<T> : EventBase { public T newValue; }
    public delegate void EventCallback<T>(T e);
    public class VisualElementGenerateVisualContentEvent : EventBase { public dynamic painter2D; }
    public class ScheduledItem { public void StartingIn(long milliseconds) { } }
    public class Scheduler { public ScheduledItem Execute(Action action) => new ScheduledItem(); }
    public interface IPanel { float scaledPixelsPerPoint { get; } }
    public class VisualElement
    {
        // Dynamic is intentional here: this is a compile-only stand-in, not a UI implementation.
        public dynamic style, resolvedStyle;
        public PickingMode pickingMode;
        public bool visible = true;
        public bool enabledSelf = true;
        public string name;
        public VisualElement parent;
        public IPanel panel;
        public Rect worldBound;
        public Scheduler schedule = new Scheduler();
        public event Action<VisualElementGenerateVisualContentEvent> generateVisualContent;
        public void Add(VisualElement v) { } public void Remove(VisualElement v) { } public void Clear() { }
        public void RemoveFromHierarchy() { }
        public void RegisterCallback<T>(EventCallback<T> callback) { } public void UnregisterCallback<T>(EventCallback<T> callback) { }
        public void SendEvent(EventBase e) { }
        public void CapturePointer(int id) { } public void ReleasePointer(int id) { } public bool HasPointerCapture(int id) => false;
        public Vector2 WorldToLocal(Vector2 p) => p; public Vector2 LocalToWorld(Vector2 p) => p;
    }
    public class Label : VisualElement { public string text; public Label() { } public Label(string t) { text = t; } }
    public class Button : VisualElement { public string text; public Button() { } public Button(Action a) { } }
    public class ScrollView : VisualElement { }
    public class Slider : VisualElement
    {
        public float value; public Slider(float min, float max) { }
        public void RegisterValueChangedCallback(EventCallback<ChangeEvent<float>> callback) { }
    }
    public class ThemeStyleSheet : ScriptableObject { }
    public class PanelSettings : ScriptableObject { public ThemeStyleSheet themeStyleSheet; public PanelScaleMode scaleMode; public Vector2Int referenceResolution; public float match; }
    public class UIDocument : Behaviour { public PanelSettings panelSettings; public VisualElement rootVisualElement = new VisualElement(); }
}

namespace UnityEngine.Accessibility
{
    public enum AccessibilityRole { None, Button }
    public enum AccessibilityState { None, Disabled }
    public class AccessibilityNode
    {
        public AccessibilityRole role;
        public AccessibilityState state;
        public Rect frame;
        public Func<Rect> frameGetter;
        public event Func<bool> invoked;
    }
    public class AccessibilityHierarchy
    {
        public AccessibilityNode AddNode(string label) => new AccessibilityNode();
        public void Clear() { }
    }
    public static class AssistiveSupport
    {
        public enum ScreenReaderStatusOverride { OSDriven, ForceDisabled, ForceEnabled }
        public static AccessibilityHierarchy activeHierarchy;
        public static ScreenReaderStatusOverride screenReaderStatusOverride;
    }
}

namespace UnityEngine.InputSystem
{
    public static class InputActionRebindingExtensions
    {
        public class RebindingOperation : IDisposable
        {
            public RebindingOperation WithControlsHavingToMatchPath(string p) => this;
            public RebindingOperation WithTimeout(float t) => this;
            public RebindingOperation OnComplete(Action<RebindingOperation> a) => this;
            public RebindingOperation OnCancel(Action<RebindingOperation> a) => this;
            public void Start() { } public void Dispose() { }
        }
    }
}

namespace UnityEngine.Playables
{
    public class PlayableAsset : ScriptableObject { }
    public struct Playable { public void SetSpeed(float speed) { } }
    public struct PlayableGraph { public Playable GetRootPlayable(int index) => new Playable(); }
}

namespace UnityEngine.Timeline
{
    public enum DirectorWrapMode { Hold, None, Loop }
    public enum DirectorUpdateMode { DCTime, GameTime, Realtime }
    public enum PlayState { Paused, Playing, Stopped }
    public class TimelineClip : Playables.PlayableAsset { public string displayName; public double start, duration; public Playables.PlayableAsset asset; }
    public class TrackAsset : ScriptableObject { public T CreateClip<T>() where T : TimelineClip, new() => new T(); }
    public class TimelineAsset : Playables.PlayableAsset
    {
        public enum DurationMode { FixedLength, FrameRate, FrameNumber, Meta }
        public DurationMode durationMode; public double fixedDuration;
        public T CreateTrack<T>(Playables.PlayableAsset asset, string name) where T : TrackAsset, new() => new T();
    }
    public class PlayableDirector : Behaviour
    {
        public Playables.PlayableAsset playableAsset; public double time; public bool playOnAwake;
        public DirectorWrapMode extrapolationMode; public DirectorUpdateMode timeUpdateMode; public PlayState state; public Playables.PlayableGraph playableGraph;
        public void Play() { } public void Stop() { } public void Evaluate() { }
        public void SetReferenceValue(PropertyName name, Object value) { } public void SetGenericBinding(TrackAsset track, Object value) { }
    }
}

namespace Unity.Cinemachine
{
    public class CinemachineVirtualCameraBase : Behaviour { }
    public struct CinemachineLensSettings { public float FieldOfView, Dutch, NearClipPlane, FarClipPlane; }
    public class CinemachineCamera : CinemachineVirtualCameraBase
    {
        public float FieldOfView, Priority; public Transform LookAt, Follow; public CinemachineLensSettings Lens;
    }
    public struct CinemachineBlendDefinition
    {
        public enum Styles { Cut, EaseInOut, EaseOut, Linear, Smooth }
        public CinemachineBlendDefinition(Styles style, float time) { }
    }
    public class CinemachineBrain : Behaviour { public CinemachineBlendDefinition DefaultBlend; }
    public class CinemachineTrack : UnityEngine.Timeline.TrackAsset { }
    public class CinemachineShot : UnityEngine.Timeline.TimelineClip { public ExposedReference<CinemachineVirtualCameraBase> VirtualCamera; }
}

namespace UnityEngine.AI
{
    public enum NavMeshPathStatus { PathInvalid, PathPartial, PathComplete }
    public enum NavMeshBuildSourceShape { Mesh, Terrain, Box, Sphere, Capsule, ModifierBox, ModifierCapsule, ModifierSphere }
    public enum NavMeshCollectGeometry { RenderMeshes, PhysicsColliders }
    public enum ObstacleAvoidanceType { NoObstacleAvoidance, LowQualityObstacleAvoidance, MedQualityObstacleAvoidance, GoodQualityObstacleAvoidance, HighQualityObstacleAvoidance }
    public struct NavMeshHit { public Vector3 position, normal; public float distance; public int mask; public bool hit; }
    public class NavMeshPath { public NavMeshPathStatus status; public Vector3[] corners = new Vector3[0]; }
    public class NavMeshData : Object { public NavMeshData() { } public NavMeshData(int i) { } }
    public class NavMeshBuildSettings
    {
        public int agentTypeID; public string name; public float agentRadius, agentHeight, agentSlope, agentClimb, minRegionArea, voxelSize;
        public bool overrideVoxelSize, overrideTileSize; public int tileSize;
    }
    public struct NavMeshBuildSource { public Matrix4x4 transform; public NavMeshBuildSourceShape shape; public int area; public Component component; public Mesh mesh; public Object sourceObject; public Vector3 size; }
    public struct NavMeshBuildMarkup { public int area; }
    public struct NavMeshDataInstance { public bool valid; public void Remove() { } }
    public static class NavMesh
    {
        public const int AllAreas = -1;
        public static bool SamplePosition(Vector3 sourcePosition, out NavMeshHit hit, float maxDistance, int areaMask) { hit = new NavMeshHit(); return false; }
        public static bool CalculatePath(Vector3 sourcePosition, Vector3 targetPosition, int areaMask, NavMeshPath path) => false;
        public static NavMeshDataInstance AddNavMeshData(NavMeshData data) => new NavMeshDataInstance();
        public static NavMeshDataInstance AddNavMeshData(NavMeshData data, Vector3 position, Quaternion rotation) => new NavMeshDataInstance();
        public static void RemoveAllNavMeshData() { } public static void RemoveNavMeshData(NavMeshDataInstance instance) { }
        public static NavMeshBuildSettings GetSettingsByID(int id) => new NavMeshBuildSettings();
        public static NavMeshBuildSettings GetSettingsByIndex(int index) => new NavMeshBuildSettings();
        public static int GetSettingsCount() => 0;
    }
    public class NavMeshAgent : Behaviour
    {
        public float speed, angularSpeed, acceleration, stoppingDistance, remainingDistance, radius, height, baseOffset;
        public bool isStopped, autoBraking, updatePosition, updateRotation, pathPending, hasPath, isOnNavMesh, autoRepath;
        public Vector3 velocity, desiredVelocity, destination, nextPosition;
        public int areaMask, agentTypeID, priority; public ObstacleAvoidanceType obstacleAvoidanceType;
        public bool SetDestination(Vector3 target) => false; public bool Warp(Vector3 newPosition) => false; public void ResetPath() { } public void SetPath(NavMeshPath p) { }
    }
    public static class NavMeshBuilder
    {
        public static void CollectSources(Bounds includedWorldBounds, int includedLayerMask, NavMeshCollectGeometry geometry, int defaultArea, List<NavMeshBuildSource> sources) { }
        public static void CollectSources(Bounds includedWorldBounds, int includedLayerMask, NavMeshCollectGeometry geometry, int defaultArea, List<NavMeshBuildMarkup> markups, List<NavMeshBuildSource> sources) { }
        public static NavMeshData BuildNavMeshData(NavMeshBuildSettings settings, List<NavMeshBuildSource> sources, Bounds localBounds, Vector3 position, Quaternion rotation) => new NavMeshData();
        public static void UpdateNavMeshData(NavMeshData data, NavMeshBuildSettings settings, List<NavMeshBuildSource> sources, Bounds localBounds) { }
        public static AsyncOperation UpdateNavMeshDataAsync(NavMeshData data, NavMeshBuildSettings settings, List<NavMeshBuildSource> sources, Bounds localBounds) => new AsyncOperation();
    }
}

namespace UnityEngine.Scripting
{
    public class AlwaysLinkAssemblyAttribute : Attribute { }
}

namespace UnityEngine.Rendering
{
    public static class RenderPipelineManager { public static RenderPipelineAsset currentPipeline; }
}

namespace UnityEngine.Rendering.Universal
{
    public static class UniversalCameraExtensions
    {
        public static UniversalAdditionalCameraData GetUniversalAdditionalCameraData(this Camera camera) => new UniversalAdditionalCameraData();
    }
}

namespace UnityEngine.Rendering.HighDefinition
{
    public enum SkyAmbientMode { Dynamic, Static }
    public enum RenderingSpace { Camera, World }
    public class PhysicallyBasedSky : VolumeComponent
    {
        public enum RenderingMode { Material, Gradient, HDRi }
        public ColorParameter groundTint = new ColorParameter();
        public BoolParameter atmosphericScattering = new BoolParameter();
        public VolumeParameter<RenderingMode> renderingMode = new VolumeParameter<RenderingMode>();
        public VolumeParameter<Material> material = new VolumeParameter<Material>();
    }
    public class HDRenderPipeline : RenderPipelineAsset { public void RequestSkyEnvironmentUpdate() { } }
    public enum LightUnit { Lumen, Lux, Candela, Ev100 }
    public static class LightUnitUtils
    {
        public static LightUnit GetNativeLightUnit(LightType type) => LightUnit.Lumen;
        public static float ConvertIntensity(Light light, float value, LightUnit from, LightUnit to) => value;
    }
    public static class HDGameObjectExtensions
    {
        public static HDAdditionalLightData AddHDLight(this GameObject go, LightType type) => go.AddComponent<HDAdditionalLightData>();
    }
}
