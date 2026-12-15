import Foundation
import CoreGraphics
import ImageIO

struct PetError: LocalizedError {
    let text: String
    init(_ text: String) { self.text = text }
    var errorDescription: String? { text }
}

struct Clip: Decodable {
    enum Kind: String, Decodable { case pose, action, transition }
    let label, from, to, file: String
    let frames, cols: Int
    let thumb: Int?
    let fresh: Bool?
    let group: String?
    let source, target: String?
    let path: [[Int]]?
    let air, light: [[Int]]?
    let colors: [Int]?
    let smileLink: [Int]?
    struct Hold: Decodable {
        let cells, start, stop, cut: Int
        let tracks: [[Int]]
    }
    let linger: Hold?
    var cellCount: Int { linger?.cells ?? frames }
    // The first leg always heads into the larger free area of this display.
    // Coordinate weights are in 1/10000 of the travel available to the panel.
    func landing(_ j: Int, from anchor: CGPoint, in area: CGRect, side: CGFloat) -> CGPoint {
        guard let rows = air, rows.indices.contains(j), rows[j].count == 4 else { return anchor }
        let a = rows[j].map { CGFloat($0) / 10000 }
        let w = max(0, area.width - side), h = max(0, area.height - side)
        var x = anchor.x - area.minX
        let y = area.maxY - side - anchor.y, flip = x > w * 0.5
        if flip { x = w - x }
        x = x * a[0] + w * a[1]
        let dy = y * a[2] + h * (y < h * 0.38 ? (1 - a[2] - a[3]) : a[3])
        return CGPoint(x: (area.minX + (flip ? w - x : x)).rounded(), y: (area.maxY - side - dy).rounded())
    }
    let travelX, travelY: Double?
    let moveStart, moveEnd: Int?
    let kind: Kind

    // Atlas coordinates grow downwards. AppKit inverts Y only at presentation.
    func travel(_ id: String) -> CGPoint {
        let fallback = id == "walk-left" ? -72.0 : id == "walk-right" ? 72.0 : 0.0
        return CGPoint(x: travelX ?? fallback, y: travelY ?? 0)
    }
    func fraction(_ index: Int) -> Double {
        let first = min(max(0, moveStart ?? 0), max(0, frames - 2))
        let last = max(first + 1, min(frames - 1, moveEnd ?? (frames - 1)))
        return min(1, max(0, Double(index - first) / Double(last - first)))
    }
}

struct Step: Equatable {
    let key: String
    var reversed = false
    // Only the swap planner may insert this marker. It is never a skin clip.
    static let wardrobe = Step(key: "@swap")
}

enum Choice: String {
    case fresh, body, food, play, ambient
}

struct ActionSection {
    let name: String
    let ids: [String]
}

// Separate decks prevent a snack or an automatic reaction from consuming
// the next surprise. Finish a round before reshuffling, with new cels first.
struct Reactions {
    private var decks: [String: [String]] = [:]
    private var outings: [String: [String]] = [:]
    private var introductions = Set<String>()
    var last = ""

    mutating func pick(_ kind: Choice, skin: Skin, pose: String) -> String? {
        let options = skin.choices(kind, at: pose)
        guard !options.isEmpty else { return nil }
        let id = pose + "/" + kind.rawValue
        var deck = decks[id] ?? []
        if deck.isEmpty {
            let featured = options.filter { skin.group($0) == "专属互动" }
            let other = options.filter { skin.group($0) != "专属互动" }
            deck = featured.shuffled() + other.filter { skin.clips[$0]?.fresh == true }.shuffled()
                 + other.filter { skin.clips[$0]?.fresh != true }.shuffled()
        }
        if kind == .ambient && deck.count == options.count,
           let lead = deck.firstIndex(where: { $0.hasSuffix("tilt") }) {
            deck.swapAt(0,lead)
        }
        if deck.first == last, options.count > 1 {
            if deck.count > 1 { deck.swapAt(0, 1) }
            else if let other = options.first(where: { $0 != last }) {
                last = other
                return other
            }
        }
        last = deck.removeFirst()
        decks[id] = deck
        return last
    }

    // Each round visits the local pose twice and each reachable sitting
    // pose once. A window seat has its own short repertoire.
    mutating func interlude(skin: Skin, pose: String, perched: Bool) -> [Step]? {
        let anchored = perched || pose == "ledge"
        let root = anchored ? "ledge" : pose
        let available = skin.poses.filter { id in
            if anchored && id != "ledge" { return false }
            if !anchored && id == "ledge" { return false }
            if skin.home == "seat" && !["seat","cross","knees"].contains(id) { return false }
            return skin.choices(.ambient, at: id).count >= 2 && skin.route(from: pose, to: id) != nil
        }
        guard available.contains(root), !perched || pose == "ledge" else { return nil }
        var rounds = outings[root] ?? []
        if rounds.isEmpty { rounds = (available + [root]).shuffled() }
        let place = rounds.removeFirst()
        outings[root] = rounds
        guard let first = pick(.ambient, skin: skin, pose: place),
              let intro = skin.route(from: pose, to: place),
              let outro = skin.route(from: place, to: pose) else { return nil }
        var ids = [first]
        var pool = skin.choices(.ambient, at: place).filter { $0 != first }
        let introduce = introductions.insert(place).inserted
        let count = Int.random(in: 2...3)
        while ids.count < count, !pool.isEmpty {
            // Pair a subtle expression with a different activity. Don't
            // repeatedly lift both hands to the cheeks within one scene.
            if ids.contains(where: { skin.group($0) == "小心情" }),
               pool.contains(where: { skin.group($0) != "小心情" }) {
                pool.removeAll { skin.group($0) == "小心情" }
            }
            let topic = skin.theme(first)
            let related = pool.filter { skin.theme($0) == topic }
            let featured = introduce && ids.count == 1 ? pool.filter { skin.group($0) == "专属互动" } : []
            let options = !featured.isEmpty ? featured : (related.isEmpty ? pool : related)
            guard let id = options.randomElement() else { break }
            ids.append(id)
            pool.removeAll { $0 == id }
        }
        last = ids.last!
        return intro + ids.map { Step(key: $0) } + outro + [Step(key: pose)]
    }
}

struct Skin: Decodable {
    let label, home: String
    let clips: [String: Clip]
    var seated: Bool { home == "seat" }
    var handTargets: Bool { !seated && clips["braid"] == nil }
    // The short-haired character's silhouette ends well inside the usual
    // braid hit zones. Keep both hands clickable while leaving the centre
    // of the jacket available for random interactions.
    func contact(count: Int, point: CGPoint, pose: String) -> String? {
        if count >= 3 { return gesture("pout", at:pose) }
        if count == 2 { return gesture("heart", at:pose) }
        let top: CGFloat = seated ? 97 : pose == "stand" ? 80 : 105
        if point.y < top { return gesture("pet", at:pose) }
        if point.x < (handTargets ? 65 : 53) { return sideReaction(left:true, at:pose) }
        if point.x > (handTargets ? 95 : 109) { return sideReaction(left:false, at:pose) }
        return nil
    }
    func freePose(_ id: String) -> String {
        id != "ledge" && clips[id]?.kind == .pose ? id : home
    }
    var tourLabel: String? {
        guard let ride = clips["ride"], ride.kind == .action, ride.air != nil else { return nil }
        switch ride.label {
        case "骑鲨鱼火箭": return "骑火箭环游桌面"
        case "圣诞小火车": return "小火车环游桌面"
        default:
            return ride.label.contains("巡游") || ride.label.contains("环游") ? ride.label : ride.label + " · 环游桌面"
        }
    }
    private func available(_ ids: [String]) -> [String] {
        ids.filter { clips[$0]?.kind == .action }
    }
    var directions: [String] {
        available([clips["profile-left"] != nil ? "profile-left" : "walk-left",
                   clips["profile-right"] != nil ? "profile-right" : "walk-right",
                   "approach", clips["depart"] != nil ? "depart" : "away", "turn"])
    }
    // Keep the old curated shortcuts, and let each new appearance supply
    // its own headline gestures. A missing clip never creates a dead row.
    func spotlight(at pose: String) -> ActionSection {
        if seated {
            let sit = ["seat": ["fishhug","monkey","peek","duck","robot"],
                       "cross": ["musicbox","arcade","magic","fish","accordion"],
                       "knees": ["snowjar","kitten","dino","frog","lantern"]]
            return ActionSection(name: "坐姿互动", ids: available(sit[pose] ?? []))
        }
        let all = poses.flatMap { actions(at: $0) }
        let special = all.filter { group($0) == "专属互动" }
        if !special.isEmpty { return ActionSection(name: "专属互动", ids: special) }
        let holiday = actions(at: home).contains { group($0) == "圣诞" }
        let curated = holiday
            ? ["tree","snowglobe","parcel","vault","skyhop","spring","bells","candycane","snowbuddy","ride","parachute","fire","fishbones"]
            : ["shoulder","powpow","vault","fishbones","fire","fire-left","ride","parachute","jump-up","jump-down","skyhop","spring","orb","chomp"]
        return ActionSection(name: holiday ? "圣诞派对" : "飞行与新互动", ids: available(curated))
    }
    func sideReaction(left: Bool, at pose: String) -> String? {
        let pair: [String]
        if seated {
            pair = pose == "cross" ? ["magic","accordion"] : pose == "knees" ? ["kitten","lantern"] : ["monkey","bubble"]
        } else if pose == "ledge" {
            pair = left ? ["fire-left","card-magic","card-kick"] : ["fire","card-bubble","card-wink"]
            return available(pair).first
        } else if clips["braid"] == nil {
            pair = left ? ["mist","orb","hello"] : ["butterfly-kiss","butterfly","wink"]
            return available(pair).first
        } else { pair = ["braid","butterfly"] }
        return gesture(pair[left ? 0 : 1], at: pose)
    }
    var canPerch: Bool {
        home == "stand" && clips["ledge"]?.kind == .pose &&
        clips["on-edge"]?.kind == .transition && clips["on-edge"]?.from == home && clips["on-edge"]?.to == "ledge"
    }
    func theme(_ id: String) -> String {
        if id.hasSuffix("tilt") { return "花园" }
        if id.hasSuffix("cheeks") { return "晚安" }
        if id.hasSuffix("beaming") { return "打招呼" }
        switch id {
        case "dance", "solo", "music", "ukulele", "drums", "accordion", "musicbox", "bells": return "音乐"
        case "stretch", "rope", "hoop", "basket", "skate", "ribbon", "joy", "bounce": return "运动"
        case "nap", "doze", "lie", "blanket", "book", "story", "lantern", "fireflies", "cocoa", "pillow": return "晚安"
        case "peek-around", "butterfly", "chick", "bee", "bloom", "dandelion", "water", "kite", "pinwheel": return "花园"
        case "gamepad", "arcade", "blocks", "spinner", "robot", "jack", "juggle", "yoyo": return "玩具"
        case "card-kick", "card-wink", "card-laugh": return "打招呼"
        case "card-doze", "card-bubble": return "发呆"
        default: return group(id)
        }
    }
    var poses: [String] {
        let order = [home, "cross", "knees", "side"]
        return clips.keys.filter { clips[$0]?.kind == .pose }.sorted {
            (order.firstIndex(of: $0) ?? 99, $0) < (order.firstIndex(of: $1) ?? 99, $1)
        }
    }
    func actions(at pose: String) -> [String] {
        let order = ["pet", "hello", "heart", "pout", "braid", "wink", "joy", "bounce", "shy",
                     "monkey", "lie", "butterfly", "snack", "bubble", "dance", "peek", "peek-around",
                     "stretch", "walk-left", "walk-right", "lift"]
        return clips.keys.filter { clips[$0]?.kind == .action && clips[$0]?.from == pose }.sorted {
            (order.firstIndex(of: $0) ?? 99, $0) < (order.firstIndex(of: $1) ?? 99, $1)
        }
    }
    func group(_ id: String) -> String {
        if let value = clips[id]?.group, !value.isEmpty { return value }
        switch id {
        case "bubble", "snack": return "吃点心"
        case "butterfly", "monkey", "kitten": return "小伙伴"
        case "dance", "bounce", "peek", "joy", "music", "star": return "玩一会"
        case "stretch", "nap", "lie", "doze", "peek-around": return "放松"
        case "walk-left", "walk-right", "lift", "profile-left", "profile-right", "approach", "depart", "turn": return "走动"
        default: return "小表情"
        }
    }
    func sections(at pose: String) -> [ActionSection] {
        let ids = actions(at: pose)
        let order = ["专属互动","小心情","新互动","圣诞","个人主页","趣味动作", "吃点心", "小伙伴", "玩一会", "放松", "小表情", "走动"]
        let groups = Dictionary(grouping: ids, by: group)
        let names = groups.keys.sorted {
            (order.firstIndex(of: $0) ?? 99, $0) < (order.firstIndex(of: $1) ?? 99, $1)
        }
        var result = [ActionSection]()
        for name in names {
            let all = groups[name]!
            let sorted = all.filter { clips[$0]?.fresh == true } + all.filter { clips[$0]?.fresh != true }
            for start in stride(from: 0, to: sorted.count, by: 12) {
                let batch = Array(sorted[start..<min(sorted.count, start + 12)])
                let suffix = sorted.count > 12 ? " \(1 + start / 12)" : ""
                result.append(ActionSection(name: name + suffix, ids: batch))
            }
        }
        return result
    }
    func choices(_ kind: Choice, at pose: String) -> [String] {
        let local = actions(at: pose).filter {
            group($0) != "走动" && $0 != "ride" && clips[$0]?.air == nil && clips[$0]?.travel($0) == .zero
        }
        switch kind {
        case .fresh:
            let fresh = local.filter { clips[$0]?.fresh == true }
            return fresh.isEmpty ? local : fresh
        case .body:
            return local.filter { !["pout", "heart", "pet"].contains($0) && !$0.hasPrefix("pet-") }
        case .ambient:
            return local.filter { id in
                guard let c = clips[id], c.to == pose, c.path == nil, c.light == nil,
                      c.travel(id) == .zero, c.source == nil, c.target == nil else { return false }
                if pose == "ledge" { return id.hasPrefix("card-") || group(id) == "专属互动" }
                return !["pout", "heart", "pet", "braid", "ride", "vault", "lift", "turn"].contains(id)
                    && !id.hasPrefix("pet-")
            }
        case .food, .play:
            let categories = kind == .food ? ["吃点心"] : ["玩一会", "小伙伴", "专属互动", "新互动", "圣诞", "个人主页"]
            let options = local.filter { categories.contains(group($0)) }
            if !options.isEmpty { return options }
            // Some poses in the original atlas had just one gesture. Choose
            // the nearest matching action and come back to the user's pose.
            let others = poses.filter { $0 != pose }.sorted {
                (route(from: pose, to: $0)?.count ?? 99) < (route(from: pose, to: $1)?.count ?? 99)
            }
            for other in others {
                let nearby = actions(at: other).filter {
                    $0 != "ride" && clips[$0]?.air == nil && clips[$0]?.travel($0) == .zero && categories.contains(group($0))
                }
                if !nearby.isEmpty { return nearby }
            }
            return []
        }
    }
    func gesture(_ role: String, at pose: String) -> String? {
        for id in [role + "-" + pose, role] where clips[id]?.kind == .action { return id }
        return nil
    }

    // Each transition is drawn once. Reverse the same cels for its return path.
    func route(from: String, to: String) -> [Step]? {
        if from == to { return [] }
        var paths: [(String, [Step])] = [(from, [])]
        var seen: Set<String> = [from]
        let links = clips.keys.filter { clips[$0]?.kind == .transition }.sorted()
        while !paths.isEmpty {
            let (at, path) = paths.removeFirst()
            for id in links {
                guard let c = clips[id], c.from == at || c.to == at else { continue }
                let backwards = c.to == at
                let next = backwards ? c.from : c.to
                guard seen.insert(next).inserted else { continue }
                let result = path + [Step(key: id, reversed: backwards)]
                if next == to { return result }
                paths.append((next, result))
            }
        }
        return nil
    }

    func plan(from: String, goal: String, returnTo: String? = nil) -> [Step]? {
        guard let clip = clips[goal], let path = route(from: from, to: clip.from) else { return nil }
        if clip.kind == .pose { return path + [Step(key: goal)] }
        let destination = returnTo ?? clip.to
        guard let back = route(from: clip.to, to: destination) else { return nil }
        return path + [Step(key: goal)] + back + [Step(key: destination)]
    }
}

struct Index: Decodable {
    let fps, size: Int
    let skins: [String: Skin]
    let swaps: [String: Clip]?
    // JSON object order is not guaranteed by either native decoder.
    static let displayOrder = ["classic","chunky","elf","heartseeker","star","crimson","firecracker","clove"]
    var looks: [String] {
        let known = Self.displayOrder.filter { skins[$0] != nil }
        return known + skins.keys.filter { !known.contains($0) }.sorted()
    }
    func nextLook(after current: String) -> String? {
        let ids = looks
        guard ids.count > 1, let i = ids.firstIndex(of: current) else { return nil }
        return ids[(i + 1) % ids.count]
    }

    static func load(_ directory: URL) throws -> Index {
        let url = directory.appendingPathComponent("index.json")
        let index = try JSONDecoder().decode(Index.self, from: Data(contentsOf: url))
        guard index.fps > 0, index.size > 0, !index.skins.isEmpty else { throw PetError("图集参数无效") }
        for (name, skin) in index.skins {
            guard skin.clips[skin.home]?.kind == .pose else { throw PetError("缺少默认姿势 \(name)") }
            for (key, clip) in skin.clips {
                if let h = clip.linger {
                    guard clip.kind == .action, clip.path == nil, clip.light == nil, clip.air == nil,
                          h.tracks.count == 12, h.cells >= clip.frames,
                          h.start < h.cut, h.cut < h.stop, h.stop < clip.frames,
                          h.tracks.allSatisfy({ $0.count >= clip.frames && $0.first == 0 &&
                              $0.last == clip.frames - 1 && $0.allSatisfy { $0 >= 0 && $0 < h.cells } })
                    else { throw PetError("表情时长数据有误 " + key) }
                }
                guard clip.frames > 0, clip.cols > 0,
                      skin.clips[clip.from]?.kind == .pose, skin.clips[clip.to]?.kind == .pose,
                      (clip.kind != .pose || (key == clip.from && key == clip.to)),
                      skin.route(from: skin.home, to: clip.from) != nil else {
                    throw PetError("动作索引有误 \(name)/\(key)")
                }
            }
        }
        for (pair, effect) in index.swaps ?? [:] {
            guard let name = effect.source, let source = index.skins[name],
                  let id = effect.target, id != name, pair == name + "-" + id,
                  let target = index.skins[id], effect.kind == .transition,
                  effect.from == source.home, effect.to == target.home, effect.frames > 0, effect.cols > 0
            else { throw PetError("切换索引有误  \(pair)") }
        }
        return index
    }
}

// The clock and pose planner have no window dependencies. Sampling uses elapsed
// time, so a delayed redraw never slows the character's next beat.
struct Playback {
    struct Costume {
        let target: String
        let skin: Skin
        let effect: Clip
    }
    private(set) var skin: Skin
    private(set) var costume: Costume?
    let fps: Double
    // The session clock counts exposures. Artwork and cheek contacts use
    // the mapped atlas index, which can exceed the original clip length.
    private(set) var take: [Int]?
    private var recentTakes = [String:Int]()
    private(set) var step: Step {
        didSet {
            take = nil
            if let h = clip.linger, let key = step.key.split(separator: "-").last {
                let last = recentTakes[String(key)]
                let choices = h.tracks.indices.filter { i in
                    if let previous = last { return abs(i - previous) >= 3 }
                    return (3...9).contains(i)
                }
                let selected = choices.randomElement() ?? 0
                take = h.tracks[selected]
                recentTakes[String(key)] = selected
            }
        }
    }
    private(set) var next = [Step]()
    var started: TimeInterval
    var dragging = false
    private(set) var playingAmbient = false
    private var rate = 1.0

    init(_ skin: Skin, fps: Int, at now: TimeInterval, pose: String? = nil) {
        self.skin = skin
        self.fps = Double(fps)
        step = Step(key: pose.flatMap { skin.clips[$0]?.kind == .pose ? $0 : nil } ?? skin.home)
        started = now
    }

    var changing: Bool { costume != nil }
    var spinning: Bool { step == .wardrobe }
    var clip: Clip { spinning ? costume!.effect : skin.clips[step.key]! }
    var following: Clip? {
        guard let item = next.first else { return nil }
        if item == .wardrobe { return costume?.effect }
        return (spinning ? costume!.skin : skin).clips[item.key]
    }
    var settlingPose: String { step.reversed ? clip.from : clip.to }
    var rest: String { changing ? skin.home : next.last?.key ?? settlingPose }
    var duration: TimeInterval { Double(take?.count ?? clip.frames) / (fps * rate) }
    // A direct instruction can end the extra breathing interval early.
    // Preserve the entrance/exit index if already outside that interval.
    private mutating func shortenHold(at now: TimeInterval) {
        guard let h = clip.linger, let row = take else { return }
        let f = max(0,(now - started)*fps*rate)
        let rest = Double(row.count - clip.frames)
        let mapped = min(f,max(Double(h.cut),f - rest))
        take = nil
        rate = max(1,min(5,(Double(clip.frames)-mapped)/24))
        started = now - mapped / (fps * rate)
    }
    var travel: CGPoint { clip.travel(step.key) }

    mutating func startAmbient(_ sequence: [Step], at now: TimeInterval) {
        guard !dragging, !changing, clip.kind == .pose, sequence.count >= 3,
              sequence.last == step, sequence.allSatisfy({ skin.clips[$0.key] != nil }) else { return }
        playingAmbient = true
        next = sequence
        step = next.removeFirst()
        started = now
        rate = 1
    }

    // Cancel the remaining story on input. An unfinished posture change
    // keeps its current drawing and finishes quickly before the new cue.
    mutating func interruptAmbient(at now: TimeInterval) {
        guard playingAmbient else { return }
        let origin = rest
        playingAmbient = false
        next.removeAll()
        if clip.kind == .transition {
            let elapsed = max(0, now - started) * rate
            rate = max(1, (Double(clip.frames) / fps - elapsed) / 0.19)
            started = now - elapsed / rate
        } else {
            step = Step(key: settlingPose)
            started = now
            rate = 1
        }
        request(origin, at: now)
    }

    // Complete the active gesture before returning to the original home pose.
    // The next skin is not installed until the last exchange frame has played.
    mutating func change(_ effect: Clip, to target: Skin, at now: TimeInterval) {
        guard !changing, !dragging, let id = effect.target,
              effect.from == skin.home, effect.to == target.home,
              let out = skin.route(from: settlingPose, to: skin.home) else { return }
        let desired = target.clips[rest]?.kind == .pose ? rest : target.home
        guard let back = target.route(from: target.home, to: desired) else { return }
        shortenHold(at: now)
        costume = Costume(target: id, skin: target, effect: effect)
        next = out + [.wardrobe] + back + [Step(key: desired)]
        if clip.kind == .pose { step = next.removeFirst(); started = now }
    }

    mutating func request(_ id: String, at now: TimeInterval, returnTo: String? = nil) {
        guard !changing, let plan = skin.plan(from: settlingPose, goal: id, returnTo: returnTo) else { return }
        shortenHold(at: now)
        next = plan
        // While a gesture is playing, replace the queue, never tear a turn in two.
        if clip.kind == .pose {
            step = next.removeFirst()
            started = now
        }
    }
    // Cut between two drawings with both palms already on the jaw. The
    // source may be part of a longer idle story, so remember its final pose.
    mutating func smile(at now: TimeInterval, cell: Int) -> Bool {
        guard !changing, !dragging, let links = clip.smileLink, links.indices.contains(cell),
              links[cell] > 0, step.key.hasSuffix("cheeks") else { return false }
        let key = String(step.key.dropLast(6)) + "beaming"
        guard let dest = skin.clips[key], dest.from == settlingPose,
              links[cell] < dest.frames, let plan = skin.plan(from: settlingPose, goal:key, returnTo: rest),
              plan.first == Step(key:key) else { return false }
        playingAmbient = false
        next = plan
        step = next.removeFirst()
        rate = 1
        started = now - (Double(links[cell]) + 0.01)/fps
        return true
    }
    mutating func advance(at now: TimeInterval) -> Bool {
        guard clip.kind != .pose, !dragging, now >= started + duration, !next.isEmpty else { return false }
        started += duration
        rate = 1
        if spinning { skin = costume!.skin }
        step = next.removeFirst()
        if clip.kind == .pose { costume = nil; playingAmbient = false }
        return true
    }
    func frame(at now: TimeInterval) -> Int {
        let tick = max(0, Int(((now - started) * fps * rate).rounded(.down)))
        let n = clip.frames
        // During a long drag, repeat only the suspended part of the lift.
        if dragging, n >= 12, tick >= n / 4 { return n / 4 + (tick - n / 4) % (n / 2) }
        if let row = take { return row[min(tick,row.count - 1)] }
        let cell = clip.kind == .pose ? tick % n : min(tick, n - 1)
        return step.reversed ? n - 1 - cell : cell
    }
    mutating func release(at now: TimeInterval) {
        let index = frame(at: now)
        dragging = false
        let n = clip.frames
        let start = index < n / 8 ? n - 1 - index : index < n * 3 / 8 ? index + n / 2 : index
        rate = max(1, Double(n - start) / (0.32 * fps))
        started = now - (Double(start) + 0.01) / (fps * rate)
    }
    func walkProgress(at now: TimeInterval) -> Double {
        if now >= started + duration { return 1 }
        return clip.fraction(frame(at: now))
    }
}

// One decoded buffer per hot clip. The bitmap supplies both the display and
// per-pixel hit testing, including the spaces between the braids and torso.
final class Sheet {
    private let bitmap: CGContext
    private let image: CGImage
    private let pixels: UnsafePointer<UInt8>
    let size: Int
    let cols: Int
    var cost: Int { bitmap.bytesPerRow * bitmap.height }

    init(_ url: URL, clip: Clip, size: Int) throws {
        guard let input = CGImageSourceCreateWithURL(url as CFURL, nil),
              let png = CGImageSourceCreateImageAtIndex(input, 0, nil),
              png.width == size * clip.cols, png.height >= ((clip.cellCount - 1) / clip.cols + 1) * size,
              let color = CGColorSpace(name: CGColorSpace.sRGB),
              let ctx = CGContext(data: nil, width: png.width, height: png.height,
                                  bitsPerComponent: 8, bytesPerRow: png.width * 4, space: color,
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue)
        else { throw PetError("读不到图集或尺寸不匹配  \(clip.file)") }
        ctx.setBlendMode(.copy)
        ctx.interpolationQuality = .none
        ctx.draw(png, in: CGRect(x: 0, y: 0, width: png.width, height: png.height))
        guard let image = ctx.makeImage(), let data = ctx.data else { throw PetError("图像解码失败  \(clip.file)") }
        self.size = size
        cols = clip.cols
        bitmap = ctx
        self.image = image
        pixels = UnsafePointer(data.assumingMemoryBound(to: UInt8.self))
    }

    func frame(_ index: Int) -> CGImage {
        let rect = CGRect(x: index % cols * size, y: index / cols * size, width: size, height: size)
        return image.cropping(to: rect)!
    }

    // Keep held exposures on the same screen buffer without redrawing them.
    func sameCel(_ a: Int, as b: Int) -> Bool {
        guard b >= 0 else { return false }
        let stride = bitmap.bytesPerRow
        let first = pixels.advanced(by: a / cols * size * stride + a % cols * size * 4)
        let second = pixels.advanced(by: b / cols * size * stride + b % cols * size * 4)
        for y in 0..<size {
            if memcmp(first.advanced(by: y * stride), second.advanced(by: y * stride), size * 4) != 0 { return false }
        }
        return true
    }

    func hits(_ index: Int, x: Int, y: Int) -> Bool {
        guard x >= 0, y >= 0, x < size, y < size else { return false }
        return pixels[(index / cols * size + y) * bitmap.bytesPerRow + (index % cols * size + x) * 4 + 3] >= 128
    }

    func verify(_ index: Int, file: String) throws {
        let first = index / cols * size * bitmap.bytesPerRow + index % cols * size * 4
        var solid = false
        var empty = false
        for y in 0..<size {
            let p = pixels.advanced(by: first + y * bitmap.bytesPerRow + 3)
            for x in 0..<size {
                if p[x * 4] >= 128 { solid = true } else { empty = true }
            }
            if solid && empty { break }
        }
        guard solid && empty, frame(index).width == size else {
            throw PetError("透明像素或角色缺失  \(file) 第 \(index + 1) 帧")
        }
    }
}

final class Library {
    let directory: URL
    let index: Index
    private let cache = NSCache<NSString, Sheet>()
    private let loader = DispatchQueue(label: "studio.pixeljinx.preload", qos: .userInitiated)

    init(_ directory: URL) throws {
        self.directory = directory
        index = try Index.load(directory)
        cache.totalCostLimit = 56 * 1024 * 1024
        cache.countLimit = 3
    }
    func open(_ c: Clip) throws -> Sheet {
        if let s = cache.object(forKey: c.file as NSString) { return s }
        let s = try Sheet(directory.appendingPathComponent(c.file), clip: c, size: index.size)
        cache.setObject(s, forKey: c.file as NSString, cost: s.cost)
        return s
    }
    func prepare(_ play: Playback) {
        guard let clip = play.following,
              cache.object(forKey: clip.file as NSString) == nil else { return }
        loader.async { [weak self] in autoreleasepool { _ = try? self?.open(clip) } }
    }
}

private func auditStories(_ skin: Skin, fps: Int) throws -> Int {
    var count = 0
    for pose in skin.poses where skin.choices(.ambient, at: pose).count >= 2 {
        for id in skin.actions(at:pose) where id.hasSuffix("cheeks") {
            var probe = Playback(skin, fps:fps, at:0, pose:pose)
            probe.startAmbient([Step(key:id),Step(key:pose),Step(key:pose)], at:0)
            guard let links = probe.clip.smileLink, links.count == probe.clip.cellCount,
                  !probe.smile(at:0,cell:0), probe.smile(at:2,cell:96),
                  probe.frame(at:2) == links[96], probe.step.key.hasSuffix("beaming"),
                  !probe.playingAmbient, probe.rest == pose else { throw PetError("托腮衔接错误 " + pose) }
            while probe.advance(at:200) {}
            guard probe.step.key==pose else { throw PetError("微笑未回位 " + pose) }
            print("Smile OK  " + skin.label + "/" + pose)
        }
        var reactions = Reactions(), visited: Set<String> = []
        for pass in 0..<20 {
            guard let plan = reactions.interlude(skin: skin, pose: pose, perched: pose == "ledge"),
                  plan.last == Step(key: pose) else { throw PetError("空闲动作未返回 " + pose) }
            var p = Playback(skin, fps: fps, at: 0, pose: pose)
            p.startAmbient(plan, at: 0)
            guard p.playingAmbient else { throw PetError("连续动作没有启动") }
            var last = pose, actions: Set<String> = []
            repeat {
                let c = p.clip, key = p.step.key
                guard (p.step.reversed ? c.to : c.from) == last, p.travel == .zero, c.air == nil,
                      c.path == nil, c.light == nil, !p.changing,
                      pose != "ledge" || (c.from == "ledge" && c.to == "ledge") else {
                    throw PetError("空闲时发生位移或姿势断开 " + key)
                }
                if c.kind == .action {
                    guard actions.insert(key).inserted, skin.choices(.ambient, at: c.from).contains(key),
                          pose != "ledge" || key.hasPrefix("card-") || skin.group(key) == "专属互动"
                    else { throw PetError("空闲动作重复或越界 " + key) }
                    visited.insert(c.from)
                }
                last = p.settlingPose
                if pass < 2 && p.playingAmbient {
                    var pressed = p
                    let t = p.started + 0.071
                    pressed.interruptAmbient(at: t)
                    guard !pressed.playingAmbient,
                          !pressed.next.contains(where: { skin.clips[$0.key]?.kind == .action }) else {
                        throw PetError("手动操作没有打断空闲动作")
                    }
                    while pressed.advance(at: 1_000) {}
                    guard pressed.step.key == pose else { throw PetError("打断后姿势错误") }
                }
            } while p.advance(at: 1_000)
            guard (2...3).contains(actions.count), p.step.key == pose, p.next.isEmpty, !p.playingAmbient
                else { throw PetError("动作组合长度或终点错误") }
            count += 1
        }
        let expected = skin.poses.filter { candidate in
            (pose == "ledge" ? candidate == pose : candidate != "ledge") &&
            skin.choices(.ambient, at: candidate).count >= 2
        }
        guard visited == Set(expected) else { throw PetError("空闲动作未轮换姿势 " + pose) }
    }
    return count
}

func audit(_ library: Library) throws {
    let index = library.index
    var totalFrames = 0, totalRoutes = 0, totalClips = 0
    let looks = index.looks
    let pairs = looks.flatMap { a in looks.filter { $0 != a }.map { a + "-" + $0 } }
    guard Set(pairs) == Set((index.swaps ?? [:]).keys) else { throw PetError("角色切换动画不完整") }
    for (i, key) in looks.enumerated() {
        if looks.count > 1 && index.nextLook(after: key) != looks[(i+1) % looks.count] {
            throw PetError("快速切换顺序异常")
        }
    }
    print("Roster OK  \(looks.joined(separator: " → "))  \(pairs.count) exchanges")
    for key in looks {
        let skin = index.skins[key]!
        let stories = try auditStories(skin, fps: index.fps)
        print("Idle OK  \(key)  \(stories) sequences")
        let count = skin.clips.values.reduce(0) { $0 + $1.frames }
        totalClips += skin.clips.count
        totalFrames += count
        for (id, clip) in skin.clips {
            try autoreleasepool {
                let sheet = try library.open(clip)
                for i in 0..<clip.cellCount { try sheet.verify(i, file: clip.file) }
                if let hold = clip.linger {
                    var p = Playback(skin, fps:index.fps, at:0, pose:clip.from)
                    var previous = -1
                    for _ in 0..<45 {
                        p.request(id,at:0)
                        guard let take=p.take,let slot=hold.tracks.firstIndex(of:take),
                              previous < 0 || abs(slot - previous) >= 3 else { throw PetError("随机时长未更新 " + id) }
                        previous=slot
                        for j in take.indices {
                            let t=(Double(j)+0.1)/p.fps
                            guard p.frame(at:t)==take[j] else { throw PetError("停留时长与播放帧不符 " + id) }
                        }
                        if let links=clip.smileLink {
                            let at=hold.cut+(take.count-clip.frames)/2
                            var tapped=p
                            let t=(Double(at)+0.1)/p.fps
                            guard tapped.smile(at:t,cell:take[at]), tapped.frame(at:t)==links[take[at]],
                                  tapped.take != nil else { throw PetError("托腮停留阶段点击无效") }
                        }
                        var cancel=p
                        let t=Double(hold.cut+2)/p.fps
                        cancel.request(clip.to,at:t)
                        guard cancel.advance(at:t+1.2),cancel.step.key==clip.to else { throw PetError("未能及时打断停留") }
                        guard !p.advance(at:p.duration-0.001), p.advance(at:p.duration+0.001),
                              p.step.key==clip.to,p.take==nil else {throw PetError("停留未回位 " + id)}
                    }
                    print("Hold OK  " + clip.file)
                }
                guard !sheet.hits(0, x: -1, y: 0), !sheet.hits(0, x: index.size, y: 9) else {
                    throw PetError("透明区检测有误")
                }
                if let fx = clip.light {
                    let count=clip.colors?.count ?? 0
                    guard fx.count==clip.frames, fx.first?.isEmpty==true, fx.last?.isEmpty==true,
                          fx.joined().allSatisfy({ ($0 >> 22)<count && ($0 & 511)+(($0 >> 17) & 31)<=320 && (($0 >> 9) & 255)<208 })
                    else { throw PetError("特效数据错误 " + id) }
                }
                if let rows = clip.air {
                    guard rows.count == clip.frames, rows.allSatisfy({$0.count==4}), rows.first == [10000,0,10000,0], rows.last==rows.first
                    else {throw PetError("巡游数据错误 " + id)}
                    for origin in [CGPoint.zero, CGPoint(x:-1680,y:60)] {
                        let limits=CGRect(origin:origin,size:CGSize(width:1540,height:883))
                        for side:CGFloat in [80,160,320] {
                            let w=limits.width-side,h=limits.height-side
                            for x in [0,round(w/2),w] {
                                for y in [0,round(h/2),h] {
                                    let start=CGPoint(x:origin.x+x,y:origin.y+y)
                                    let path=rows.indices.map { clip.landing($0,from:start,in:limits,side:side) }
                                    let xs=path.map{$0.x},ys=path.map{$0.y}
                                    guard path.first==start, path.last==start,
                                          path.allSatisfy({ limits.contains(CGRect(x:$0.x,y:$0.y,width:side,height:side)) }),
                                          xs.max()!-xs.min()! > w*0.9, ys.max()!-ys.min()! > h*0.6
                                    else {throw PetError("巡游越界或未回原位 " + id)}
                                }
                            }
                        }
                    }
                }
                if let positions = clip.path {
                    guard positions.count == clip.frames, positions.first == [0,0], positions.last == [0,0],
                          positions.allSatisfy({ $0.count == 2 }) else { throw PetError("路径数据错误  \(id)") }
                }
                if clip.travel(id) != .zero {
                    let a = clip.moveStart ?? 0, b = min(clip.frames - 1, clip.moveEnd ?? (clip.frames - 1))
                    guard a >= 0, b > a, clip.fraction(a) == 0, clip.fraction(b) == 1,
                          clip.fraction(0) == 0 && clip.fraction(clip.frames - 1) == 1
                    else { throw PetError("位移时间错误  \(id)") }
                }
            }
        }
        for origin in skin.poses {
            let ids = skin.sections(at: origin).flatMap { $0.ids }
            guard ids.sorted() == skin.actions(at: origin).sorted() else { throw PetError("菜单缺少动作  \(origin)") }
            for channel in [Choice.fresh, .body, .food, .play, .ambient] {
                var draw = Reactions()
                let expected = skin.choices(channel, at: origin)
                var seen: Set<String> = []
                for round in 0..<(expected.count * 2) {
                    if round == expected.count { seen.removeAll() }
                    let previous = draw.last
                    guard let choice = draw.pick(channel, skin: skin, pose: origin),
                          expected.contains(choice), seen.insert(choice).inserted,
                          (choice != previous || expected.count == 1)
                    else { throw PetError("随机动作重复  \(origin)/\(channel.rawValue)") }
                }
            }
            for (goal, target) in skin.clips where target.kind != .transition {
                var state = Playback(skin, fps: index.fps, at: 0)
                state.request(origin, at: 0)
                while state.advance(at: 1_000) {}
                guard state.step.key == origin else { throw PetError("切换姿势失败  \(origin)") }
                state.request(goal, at: 1_001)
                var sawTarget = false, previous = origin
                repeat {
                    let s = state.step, c = state.clip
                    let first = state.frame(at: state.started)
                    let last = state.frame(at: state.started + state.duration - 0.0001)
                    guard (s.reversed ? c.to : c.from) == previous, first == (s.reversed ? c.frames - 1 : 0),
                          last == (s.reversed ? 0 : c.frames - 1) else { throw PetError("帧序错误  \(origin) → \(goal)") }
                    if s.key == goal { sawTarget = true }
                    previous = state.settlingPose
                } while state.advance(at: 2_000)
                guard sawTarget, state.step.key == target.to, state.next.isEmpty else {
                    throw PetError("动作衔接失败  \(origin) → \(goal)")
                }
                if target.kind == .action {
                    var roundTrip = Playback(skin, fps: index.fps, at: 0, pose: origin)
                    roundTrip.request(goal, at: 0, returnTo: origin)
                    while roundTrip.advance(at: 2_000) {}
                    if roundTrip.step.key != origin { throw PetError("动作后没有回到原姿势  \(origin)/\(goal)") }
                }
                totalRoutes += 1
            }
        }
        print("\(key) \(skin.poses.count) poses, \(skin.clips.count) clips, \(count) frames")
    }
    for (_, effect) in index.swaps ?? [:] {
        let source=effect.source!
        let before = index.skins[source]!, after = index.skins[effect.target!]!
        let atlas = try library.open(effect)
        for i in 0..<effect.frames { try atlas.verify(i, file: effect.file) }
        totalFrames += effect.frames
        totalClips += 1
        for pose in before.poses {
            for mode in 0..<2 {
                var p = Playback(before, fps: index.fps, at: 0, pose: pose)
                if mode == 1, let id = before.actions(at: pose).first { p.request(id, at: 0) }
                p.change(effect, to: after, at: 0)
                var spins = 0, current = pose
                repeat {
                    let clip = p.clip
                    guard (p.step.reversed ? clip.to : clip.from) == current else { throw PetError("换装断帧  \(pose)") }
                    if p.spinning {
                        spins += 1
                        guard clip.file == effect.file && current == before.home else { throw PetError("换装起点错误") }
                    }
                    current = p.settlingPose
                    if p.changing {
                        let queue = p.next
                        p.request("heart", at: 0)
                        if p.next != queue { throw PetError("换装意外中断") }
                    }
                } while p.advance(at: 1_000)
                let final = after.poses.contains(pose) ? pose : after.home
                guard !p.changing, spins == 1, p.skin.home == after.home, p.step.key == final
                else { throw PetError("换装还原失败  \(pose)") }
                totalRoutes += 1
            }
        }
        print("Swap OK  \(source) → \(effect.target!)  \(effect.frames) frames, \(2 * before.poses.count) routes")
    }
    print("OK  \(index.fps) fps, \(totalClips) clips, \(totalFrames) frames, \(totalRoutes) playback routes")
}
