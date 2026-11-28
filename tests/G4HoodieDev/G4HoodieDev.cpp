// G4HoodieDev - in-game test of the G4Hoodie content plugin. Not shipped; installed only for a run.
// Loads the team room, then:
//   1. reads BP_GameInstance.OutfitItems (filled by GetItems from the asset registry) and logs every category's
//      item count and whether /G4Hoodie/DA_Shirt_CryeG4Hoodie is in it - the kit station lists exactly these;
//   2. puts the item on the player through the game's own gear manager (SetOutfitItem) in Multicam, Black and
//      Khaki, logs which skeletal mesh components now draw SK_CryeG4Hoodie, and captures the player each time
//      (scene capture, BaseColor, exported as PNG to [Test] ShotDir).
#include <GML/GML.hpp>
#include <windows.h>
#include <cmath>
#include <cstring>

using namespace gml;

GML_PLUGIN("com.remarrow.g4hoodiedev", "G4HoodieDev", "0.1.0");

struct Vec { double x, y, z; };
struct Rot { double pitch, yaw, roll; };

static const char* ITEM = "/G4Hoodie/DA_Shirt_CryeG4Hoodie.DA_Shirt_CryeG4Hoodie";
static std::string s_shotDir;
static int s_step = -1;
static ULONGLONG s_at = 0;
static Object s_gear, s_item, s_rt, s_cap;
static uint8_t s_cat = 0;

static std::string NameStr(uint64_t n) { char b[128] = ""; API->NameToString(n, b, sizeof b); return b; }
static std::wstring W(const std::string& s) { return std::wstring(s.begin(), s.end()); }

static Object Pawn() {
    Params p(Lib("GameplayStatics"), "GetPlayerPawn");
    p.SetObj("WorldContextObject", Object(API->WorldContext())).Set("PlayerIndex", (int32_t)0).Call();
    return p.Return<GUObject*>();
}

// BP_GameInstance.OutfitItems: TMap<EGearItem, FOutfitItemList{TArray<UOutfitItem_C*> Items}>
static void LogOutfitItems() {
    Object gi(API->WorldContext());
    GFProperty* prop = API->FindProperty(gi.Struct(), "OutfitItems");
    if (!prop) { Error("OUTFITITEMS property not found on {}", gi.Name()); return; }
    struct Ctx { GUObject* ours; int found; } ctx{s_item.ptr, -1};
    int n = API->MapForEach(gi.PropPtr("OutfitItems"), prop, [](void* u, void* key, void* value) -> int {
        auto* c = (Ctx*)u;
        auto* items = (GML_TArray*)value;   // the struct's only member, at offset 0
        bool has = false;
        std::string names;
        for (int i = 0; i < items->Num; i++) {
            GUObject* o = ((GUObject**)items->Data)[i];
            if (o == c->ours) has = true;
            if (i < 40) names += Object(o).Name() + " ";
        }
        if (has) c->found = *(uint8_t*)key;
        Log("OUTFITITEMS category {}: {} items{}", *(uint8_t*)key, items->Num, has ? "  <-- includes DA_Shirt_CryeG4Hoodie" : "");
        if (has) Log("  {}", names);
        return 0;
    }, &ctx);
    Log("OUTFITITEMS {} categories; G4Hoodie item {}", n, ctx.found >= 0 ? "LISTED in category " + std::to_string(ctx.found) : std::string("NOT LISTED"));
}

// Is the fabric override live? DA_MaterialData_Characters.Materials should have 100 entries with our MI -> 107, and the
// four outfit arrays 108 slices (memory size grows by one slice).
static void LogFabricOverride() {
    Object md = FindObject("/Game/Characters/Common/DA_MaterialData_Characters.DA_MaterialData_Characters");
    if (!md) md = LoadObject("/Game/Characters/Common/DA_MaterialData_Characters.DA_MaterialData_Characters");
    if (!md) { Error("FABRIC DA_MaterialData_Characters not found"); return; }
    GFProperty* prop = API->FindProperty(md.Struct(), "Materials");
    struct Ctx { int ours; std::string max; int maxv; } ctx{-1, "", -1};
    int n = API->MapForEach(md.PropPtr("Materials"), prop, [](void* u, void* key, void* value) -> int {
        auto* c = (Ctx*)u;
        Object k(*(GUObject**)key);
        int v = *(int32_t*)value;
        if (k && k.Name() == "MI_G4Hoodie_Fabric") c->ours = v;
        if (v > c->maxv) { c->maxv = v; c->max = k ? k.Name() : "null"; }
        return 0;
    }, &ctx);
    Log("FABRIC Materials map: {} entries; MI_G4Hoodie_Fabric -> {}; highest slice {} ({})", n, ctx.ours, ctx.maxv, ctx.max);
    for (const char* a : {"Diffuse", "IDMap", "Normal", "ORM"}) {
        std::string p = std::string("/Game/Characters/Common/") + a + "." + a;
        Object t = FindObject(p.c_str());
        if (!t) t = LoadObject(p.c_str());
        if (!t) { Log("FABRIC array {} not loaded", a); continue; }
        int64_t mem = -1;
        if (API->FindFunction(t.Struct(), "Blueprint_GetMemorySize")) { Params m(t, "Blueprint_GetMemorySize"); m.Call(); mem = m.Return<int64_t>(); }
        Log("FABRIC array {}: {} memory {}", a, t.Path(), mem);
    }
}

static void LogMeshes(const char* when) {
    int ours = 0;
    for (auto& c : FindAllOf("SkeletalMeshComponent")) {
        Params gm(c, "GetSkeletalMeshAsset");
        gm.Call();
        Object m(gm.Return<GUObject*>());
        if (!m) continue;
        std::string mp = m.Path();
        bool hit = mp.find("/G4Hoodie/") == 0;
        if (mp.find("/Game/Characters/Shirts/") == 0 || mp.find("/Game/Characters/Common/") == 0 || hit) {
            Object owner(API->GetOuter(c.ptr));
            Params vis(c, "IsVisible"); vis.Call();
            Log("COMP {} [{}] of {} draws {} visible={}", when, c.Name(), owner.Name(), mp, vis.Return<bool>());
        }
        if (hit) {
            ours++;
            Params nm(c, "GetNumMaterials"); nm.Call();
            std::string mats;
            for (int s = 0; s < nm.Return<int32_t>(); s++) {
                Params gmat(c, "GetMaterial"); gmat.Set("ElementIndex", (int32_t)s).Call();
                mats += Object(gmat.Return<GUObject*>()).Path() + " ";
            }
            Params vis(c, "IsVisible"); vis.Call();
            Log("MESH {} draws {} visible={} materials: {}", c.Name(), m.Path(), vis.Return<bool>(), mats);
        }
    }
    Log("MESH {} component(s) draw the G4Hoodie mesh", ours);
}

static void EnsureCapture() {
    if (s_rt) return;
    Params rt(Lib("KismetRenderingLibrary"), "CreateRenderTarget2D");
    rt.SetObj("WorldContextObject", Object(API->WorldContext())).Set("Width", (int32_t)1024).Set("Height", (int32_t)1024)
        .Set("Format", (uint8_t)2).Call();
    s_rt = rt.Return<GUObject*>();
    Params mk(Lib("KismetMathLibrary"), "MakeTransform");
    mk.Set("Scale", Vec{1, 1, 1}).Call();
    GML_PropInfo xi;
    API->GetPropertyInfo(API->FindProperty((GUStruct*)API->FindFunction(Lib("KismetMathLibrary").Struct(), "MakeTransform"), "ReturnValue"), &xi);
    Params b(Lib("GameplayStatics"), "BeginDeferredActorSpawnFromClass");
    b.SetObj("WorldContextObject", Object(API->WorldContext())).Set("ActorClass", FindClass("SceneCapture2D")).Set("CollisionHandlingOverride", (uint8_t)1);
    std::memcpy(b.Ptr("SpawnTransform"), mk.Ptr("ReturnValue"), xi.size);
    b.Call();
    Object actor = b.Return<GUObject*>();
    Params f(Lib("GameplayStatics"), "FinishSpawningActor");
    f.SetObj("Actor", actor);
    std::memcpy(f.Ptr("SpawnTransform"), mk.Ptr("ReturnValue"), xi.size);
    f.Call();
    s_cap = actor.GetObj("CaptureComponent2D");
    s_cap.Set<GUObject*>("TextureTarget", s_rt.ptr);
    s_cap.Set("CaptureSource", (uint8_t)7);   // SCS_BaseColor
    s_cap.SetBool("bCaptureEveryFrame", false);
    s_cap.Set("FOVAngle", 50.0f);
}

static void Capture(const std::string& file) {
    EnsureCapture();
    Object pawn = Pawn();
    Vec o{};
    Params gc(pawn, "K2_GetComponentsByClass");
    gc.Set("ComponentClass", FindClass("SkeletalMeshComponent")).Call();
    auto* arr = (GML_TArray*)gc.Ptr("ReturnValue");
    for (int i = 0; arr && i < arr->Num; i++) {
        Object c(((GUObject**)arr->Data)[i]);
        Params bi(c, "GetBoneIndex");
        *(uint64_t*)bi.Ptr("BoneName") = API->MakeName("spine_03");
        bi.Call();
        if (bi.Return<int32_t>() < 0) continue;
        Params sl(c, "GetSocketLocation");
        sl.Set("InSocketName", API->MakeName("spine_03")).Call();
        o = sl.Return<Vec>();
        break;
    }
    double reach = 150;
    Params ar(pawn, "K2_GetActorRotation");
    ar.Call();
    double yaw = ar.Return<Rot>().yaw * 3.14159265358979 / 180;
    struct View { const char* name; Vec at; } views[] = {
        {"front", {o.x + std::cos(yaw) * reach, o.y + std::sin(yaw) * reach, o.z + reach * 0.3}},
        {"side", {o.x - std::sin(yaw) * reach, o.y + std::cos(yaw) * reach, o.z + reach * 0.3}},
        {"above", {o.x + std::cos(yaw) * reach * 0.2, o.y + std::sin(yaw) * reach * 0.2, o.z + reach}},
        {"back", {o.x - std::cos(yaw) * reach, o.y - std::sin(yaw) * reach, o.z + reach * 0.3}},
    };
    for (auto& v : views) {
        Params look(Lib("KismetMathLibrary"), "FindLookAtRotation");
        look.Set("Start", v.at).Set("Target", o).Call();
        Params mv(Object(API->GetOuter(s_cap.ptr)), "K2_SetActorLocationAndRotation");
        mv.Set("NewLocation", v.at).Set("NewRotation", look.Return<Rot>()).Set("bSweep", false).Set("bTeleport", true).Call();
        Params cs(s_cap, "CaptureScene");
        cs.Call();
        Params ex(Lib("KismetRenderingLibrary"), "ExportRenderTarget");
        ex.SetObj("WorldContextObject", Object(API->WorldContext())).SetObj("TextureRenderTarget", s_rt)
            .SetString("FilePath", W(s_shotDir)).SetString("Filename", W(file + "_" + v.name + ".png")).Call();
    }
    Log("SHOT {}", file);
}

static void Wear(const char* color) {
    struct { GUObject* data; uint64_t color; } item{s_item.ptr, API->MakeName(color)};
    Params so(s_gear, "SetOutfitItem");
    std::memcpy(so.Ptr("GearItem"), &item, sizeof item);
    so.Call();
    Params a(s_gear, "ApplyColor");
    a.Set("Category", s_cat).Set("Color", API->MakeName(color)).Call();
    Log("WEAR {} in {}", s_item.Name(), color);
}

static void Step() {
    if (GetTickCount64() < s_at) return;
    switch (s_step) {
        case 0: {
            s_item = FindObject(ITEM);
            if (!s_item) { s_item = LoadObject(ITEM); Log("ITEM was not loaded yet; LoadObject -> {}", s_item ? "ok" : "null"); }
            Object pawn = Pawn();
            for (auto& g : FindAllOf("BP_GearManagerComponent_C"))
                if (API->GetOuter(g.ptr) == pawn.ptr) s_gear = g;
            if (!s_item || !s_gear) { Error("missing pieces: item {} gear {}", s_item.Name(), s_gear.Name()); Log("DEV TEST COMPLETE"); s_step = 99; return; }
            s_cat = s_item.Get<uint8_t>("Category");
            Object mesh = s_item.GetObj("Mesh");
            Log("ITEM {} category {} mesh {}", s_item.Path(), s_cat, mesh ? mesh.Path() : std::string("NULL"));
            LogOutfitItems();
            LogFabricOverride();
            LogMeshes("before");
            Capture("before");
            Wear("Multicam");
            s_step = 1; s_at = GetTickCount64() + 4000;
            return;
        }
        case 1: LogMeshes("after"); Capture("g4hoodie_multicam"); Wear("Black"); s_step = 2; s_at = GetTickCount64() + 3000; return;
        case 2: Capture("g4hoodie_black"); Wear("Khaki"); s_step = 3; s_at = GetTickCount64() + 3000; return;
        case 3: Capture("g4hoodie_khaki"); LogMeshes("end"); Log("DEV TEST COMPLETE"); s_step = 99; return;
    }
}

GML_AWAKE() {
    s_shotDir = Config.Bind<std::string>("Test", "ShotDir", "", "Where the captures go.").Value();
    On(GML_EVENT_WORLD_BEGIN_PLAY, [](void* gm) {
        std::string level = Object((GUObject*)gm).Path();
        if (level.find("/Game/Maps/MainMenu/") == 0) {
            Params p(Lib("GameplayStatics"), "OpenLevel");
            p.SetObj("WorldContextObject", Object(API->WorldContext())).Set("LevelName", API->MakeName("/Game/Maps/TeamRoom/Teamroom")).Set("bAbsolute", true).Call();
        } else if (level.find("Teamroom") != std::string::npos) {
            s_step = 0;
            s_at = GetTickCount64() + 20000;
        }
    });
    On(GML_EVENT_TICK, [](void*) { if (s_step >= 0 && s_step < 99) Step(); });
    return 0;
}
