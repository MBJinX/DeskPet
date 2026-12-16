import Foundation

// Use the same categories, per-look identifiers and timing ranges as Windows.
enum Category: String, Codable, CaseIterable {
    case mood, daily, play, move, special

    var title: String {
        switch self {
        case .mood: return "表情互动"
        case .daily: return "日常生活"
        case .play: return "玩耍娱乐"
        case .move: return "移动探索"
        case .special: return "角色专属"
        }
    }
}

enum Pace: Int, Codable, CaseIterable {
    case quiet, natural, lively
    var title: String { ["安静", "自然", "活泼"][rawValue] }
    var action: ClosedRange<Double> { [40...90, 12...30, 5...15][rawValue] }
    var posture: ClosedRange<Double> { [180...480, 60...180, 30...90][rawValue] }
    var timing: String {
        "小动作间隔 \(Int(action.lowerBound))～\(Int(action.upperBound)) 秒"
    }
    var poseTiming: String {
        let unit = self == .lively ? 1 : 60
        return "换姿势间隔 \(Int(posture.lowerBound)/unit)～\(Int(posture.upperBound)/unit) " +
            (unit == 1 ? "秒" : "分钟")
    }
}

struct PetOptions: Codable, Equatable {
    var automatic = true
    var autoPose = true
    var pace = Pace.natural
    var roam = false
    var autoTour = false
    var autoLook = false
    var muted = Set<Category>()
    var favorites = Set<String>()
    var alwaysOnTop = true
    var hideFullscreen = true
    var perchEnabled = true
    var chimesOn = false
    var passThrough = false

    static func load(_ defaults: UserDefaults, automatic: Bool) -> Self {
        if let data = defaults.data(forKey: "deskPetOptions23"),
           let value = try? JSONDecoder().decode(Self.self, from: data) { return value }
        var value = Self()
        value.automatic = automatic
        value.chimesOn = defaults.bool(forKey: "wardrobeSounds")
        value.perchEnabled = defaults.object(forKey: "sitOnDrop") as? Bool ?? true
        return value
    }
    func save(_ defaults: UserDefaults) {
        if let data = try? JSONEncoder().encode(self) { defaults.set(data, forKey: "deskPetOptions23") }
    }
}

extension Skin {
    func poseName(_ id: String) -> String { id == "stand" ? "站姿" : clips[id]?.label ?? id }

    func category(_ id: String) -> Category {
        guard let c = clips[id] else { return .play }
        if c.air != nil || c.path != nil || c.travel(id) != .zero || id.hasPrefix("jump-") ||
            ["ride", "parachute", "skyhop", "spring"].contains(id) { return .move }
        switch group(id) {
        case "走动": return .move
        case "专属互动", "圣诞": return .special
        case "小表情", "小心情": return .mood
        case "吃点心", "放松": return .daily
        case "个人主页":
            if ["card-wink","card-laugh"].contains(id) { return .mood }
            if ["card-doze","card-kick"].contains(id) { return .daily }
            return id == "card-bubble" ? .play : .special
        case "新互动": return seated ? .play : .special
        default: return .play
        }
    }
}

struct ActionFilter: Equatable, Hashable {
    var query = ""
    var pose = ""
    var section = ""
}

struct ActionCatalog {
    struct Entry: Identifiable {
        let id, key, title, pose, poseName: String
        let category: Category
        let fresh, featured: Bool
    }
    let entries: [Entry]
    init(skin: Skin, look: String) {
        let all = skin.poses.flatMap { pose in
            skin.actions(at: pose).sorted().map { id -> Entry in
                let c = skin.clips[id]!
                return Entry(id: id, key: look + "/" + id, title: c.label, pose: pose,
                             poseName: skin.poseName(pose), category: skin.category(id),
                             fresh: c.fresh == true, featured: skin.group(id) == "专属互动" && pose != "ledge")
            }
        }
        entries = all.filter(\.featured) + all.filter { !$0.featured }
    }

    func matching(_ filter: ActionFilter, favorites: Set<String>? = nil) -> [Entry] {
        let term = filter.query.trimmingCharacters(in: .whitespacesAndNewlines).lowercased()
        return entries.filter { entry in
            if let favorites, !favorites.contains(entry.key) { return false }
            if !filter.pose.isEmpty && entry.pose != filter.pose { return false }
            if filter.section == "fun" {
                if !entry.fresh { return false }
            } else if !filter.section.isEmpty && entry.category.rawValue != filter.section { return false }
            return term.isEmpty || "\(entry.title) \(entry.id) \(entry.poseName)".lowercased().contains(term)
        }
    }
}

// All deadlines use the player's monotonic clock. Finishing an idle gesture
// moves only the action deadline. A pending posture change gets the next turn.
struct IdleSchedule {
    enum Cue: Equatable { case pose(String), action(String), look(String) }
    var actionAt = 0.0
    var poseAt = 0.0
    var lookAt = 0.0
    private var recent: [String] = []
    private var restingPose: String?

    mutating func delayAction(_ t: Double, _ pace: Pace) {
        actionAt = t + Double.random(in: pace.action)
    }
    mutating func reschedule(_ t: Double, _ pace: Pace) {
        delayAction(t, pace)
        poseAt = t + Double.random(in: pace.posture)
    }
    mutating func arrive(_ pose: String, at t: Double, pace: Pace, changedLook: Bool = false) {
        if changedLook || lookAt == 0 {
            lookAt = t + 180
            recent.removeAll()
        }
        if changedLook || pose != restingPose || poseAt == 0 { reschedule(t, pace) }
        else { delayAction(t, pace) }
        restingPose = pose
    }
    mutating func resume(after interval: Double) {
        actionAt += interval
        if poseAt != 0 { poseAt += interval }
        lookAt += interval
    }
    private mutating func pick(_ ids: [String]) -> String? {
        let unused = ids.filter { !recent.contains($0) }
        guard let id = (unused.isEmpty ? ids : unused).randomElement() else { return nil }
        recent.append(id)
        if recent.count > 4 { recent.removeFirst() }
        return id
    }
    mutating func next(at t: Double, skin: Skin, pose: String, options: PetOptions,
                       onWindow: Bool, attached: Bool, otherLooks: [String],
                       roll: (Int) -> Bool = { Int.random(in: 0..<$0) == 0 }) -> Cue? {
        guard options.automatic else { return nil }
        if options.autoPose && t >= poseAt {
            poseAt = t + Double.random(in: options.pace.posture)
            if !onWindow {
                if !skin.seated && pose != "stand" { return .pose("stand") }
                if let target = skin.poses.filter({ $0 != pose && $0 != "stand" }).randomElement() {
                    return .pose(target)
                }
            }
        }
        guard t >= actionAt else { return nil }
        delayAction(t, options.pace)
        if options.autoLook && !attached && t >= lookAt && !otherLooks.isEmpty && roll(12),
           let target = otherLooks.randomElement() { return .look(target) }
        if pose == skin.home && !attached {
            if options.autoTour && skin.tourLabel != nil && roll(10) { return .action("ride") }
            if options.roam && roll(6),
               let walk = pick(skin.actions(at: pose).filter({ $0.hasPrefix("profile-") || $0.hasPrefix("walk-") })) {
                return .action(walk)
            }
        }
        let candidates = skin.choices(.ambient, at: pose).filter { id in
            let group = skin.category(id)
            return group != .move && !options.muted.contains(group)
        }
        return pick(candidates).map(Cue.action)
    }
}

func auditActivity(_ skin: Skin, key: String) throws {
    let catalog = ActionCatalog(skin: skin, look: key)
    let all = Set(skin.clips.keys.filter { skin.clips[$0]?.kind == .action })
    let ids = Category.allCases.flatMap { catalog.matching(ActionFilter(section: $0.rawValue)).map(\.id) }
    guard ids.count == all.count, Set(ids) == all,
          catalog.matching(ActionFilter(section: "fun")).count == all.filter({ skin.clips[$0]?.fresh == true }).count,
          catalog.matching(ActionFilter(query: " " + (skin.clips["card-kick"]?.label ?? "") + " ")).map(\.id) == ["card-kick"],
          catalog.matching(ActionFilter(pose: "ledge"), favorites: [key + "/card-kick"]).count == 1,
          catalog.matching(ActionFilter(), favorites: ["different/card-kick"]).isEmpty else {
        throw PetError("动作库筛选或收藏错误 " + key)
    }
    for pace in Pace.allCases {
        var schedule = IdleSchedule()
        schedule.arrive(skin.home, at: 0, pace: pace)
        guard pace.action.contains(schedule.actionAt), pace.posture.contains(schedule.poseAt) else {
            throw PetError("自主生活间隔错误")
        }
        var prefs = PetOptions()
        prefs.pace = pace
        prefs.autoPose = false
        prefs.autoLook = true
        prefs.muted = Set(Category.allCases)
        func randomCue(_ t: Double, open: Bool = false) -> IdleSchedule.Cue? {
            schedule.actionAt = 0
            return schedule.next(at: t, skin: skin, pose: skin.home, options: prefs, onWindow: false,
                                 attached: false, otherLooks: open ? [] : ["other"], roll: { _ in true })
        }
        guard randomCue(179) == nil, randomCue(180, open: true) == nil, randomCue(180) == .look("other")
        else { throw PetError("随机换装间隔或面板保护错误") }
        prefs.autoLook = false
        prefs.autoTour = true
        guard randomCue(200) == .action("ride") else { throw PetError("随机巡游错误 " + key) }
        prefs.autoTour = false
        prefs.roam = true
        let walk = randomCue(220)
        if case let .action(id) = walk {
            guard !skin.seated, id.hasPrefix("walk-") || id.hasPrefix("profile-") else { throw PetError("随机走动错误") }
        } else if !skin.seated { throw PetError("无法走动 " + key) }
        let loaded = try JSONDecoder().decode(PetOptions.self, from: JSONEncoder().encode(prefs))
        guard loaded == prefs else { throw PetError("偏好保存失败") }
    }
}
