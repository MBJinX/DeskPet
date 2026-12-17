import AppKit
import ImageIO

struct VisitStory: Decodable {
    enum Motion: String, Decodable { case flutter, pass, rise, bounce, still }
    let id, visitor, title, host, guest, icon: String
    let motion: Motion
}

struct VisitBook {
    let stories: [VisitStory]
    let icons: [String: CGImage]

    init(_ library: Library) throws {
        struct Contents: Decodable {
            let scenes: [VisitStory]
            let icons: [String]
        }
        let dir = library.directory.deletingLastPathComponent().appendingPathComponent("visits")
        let data = try Data(contentsOf: dir.appendingPathComponent("visits.json"))
        let contents = try JSONDecoder().decode(Contents.self, from: data)
        stories = contents.scenes
        var images: [String: CGImage] = [:]
        for id in contents.icons {
            let url = dir.appendingPathComponent(id + ".png")
            guard let source = CGImageSourceCreateWithURL(url as CFURL, nil),
                  let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
                  image.width == 32 && image.height == 32 else { throw PetError("缺少串门插图 " + id) }
            images[id] = image
        }
        guard Set(stories.map(\.icon) + ["bubble", "spark", "heart"]).isSubset(of: images.keys) else {
            throw PetError("串门插图不完整")
        }
        icons = images
    }
}

// Only the on/off switch is saved. The cast and the next appearance belong
// to this session and share the idle clock's suspension during pause or hide.
struct VisitSchedule {
    var due: TimeInterval
    private var previousGuest: String?
    private var previousSillGuest: String?
    private var previousStory: String?
    private var lastStoryByGuest = [String:String]()

    init(at t: TimeInterval) { due = t + .random(in: 300...600) }

    mutating func reserve(at t: TimeInterval, host: String, requested: String? = nil,
                          looks: [String], stories: [VisitStory], onSill: Bool = false) -> (String, VisitStory)? {
        let previous = onSill ? previousSillGuest : previousGuest
        let others = looks.filter { $0 != host && $0 != previous }
        let favorite = host == "clove" ? "classic" : "clove"
        let guest: String
        if let id = requested {
            guard id != host, looks.contains(id) else { return nil }
            guest = id
        } else if others.contains(favorite) {
            // Alternate the familiar face with a random visitor. Rolling
            // 50% only when eligible would yield one in three overall.
            guest = favorite
        } else {
            guard let id = others.randomElement() else { return nil }
            guest = id
        }
        if onSill {
            guard let still = stories.first(where: { $0.motion == .still }) else { return nil }
            previousSillGuest = guest
            due = t + .random(in: 1200...2400)
            return (guest, still)
        }
        let shared = stories.filter { $0.visitor == "*" && $0.motion != .still && $0.id != previousStory }
        let own = stories.first { $0.visitor == guest && $0.id != lastStoryByGuest[guest] }
        guard let story = own ?? shared.randomElement() else { return nil }
        previousGuest = guest
        previousStory = story.id
        lastStoryByGuest[guest] = story.id
        due = t + .random(in: 1200...2400)
        return (guest, story)
    }
}

private func progress(_ t: Double, _ start: Double, _ end: Double) -> Double {
    min(1, max(0, (t-start)/(end-start)))
}

private func ease(_ fraction: Double) -> Double {
    fraction * fraction * (3 - 2 * fraction)
}

// Use each character's real transition graph, including the route back.
// Keeping the host's regular Playback untouched also preserves the resting
// posture, idle queue and any live window attachment on interruption.
final class VisitRole {
    struct Cue {
        let step: Step
        let begin, end: TimeInterval
    }
    let skin: Skin
    private(set) var cues = [Cue]()
    private var active: Int?
    private var sheet: Sheet?

    init(skin: Skin, pose: String, goal: String, visitor: Bool, onSill: Bool) throws {
        self.skin = skin
        guard let action = skin.clips[goal], action.kind == .action,
              let before = skin.route(from: pose, to: action.from),
              let after = skin.route(from: action.to, to: pose) else { throw PetError("串门动作无法衔接 " + goal) }
        func append(_ step: Step, _ start: Double, _ end: Double) {
            cues.append(Cue(step: step, begin: start, end: end))
        }
        func transitions(_ path: [Step], _ start: Double, _ end: Double) {
            guard !path.isEmpty else { return }
            let span = (end-start) / Double(path.count)
            for (i, step) in path.enumerated() {
                append(step, start + Double(i)*span, start + Double(i+1)*span)
            }
        }
        if onSill {
            guard pose == "ledge", action.from == pose, action.to == pose else {
                throw PetError("窗沿串门需要卡片坐")
            }
            append(Step(key: goal), visitor ? 1.2 : 1.65, 4.60)
            // A quiet pause for the two eye movements, then trade gestures.
            append(Step(key: visitor ? "card-tilt" : "card-kick"), 6.45, 8.48)
            append(Step(key: "card-beaming"), 8.50, VisitScene.duration)
            guard cues.allSatisfy({ skin.clips[$0.step.key]?.from == "ledge" }) else {
                throw PetError("缺少窗沿动作 " + skin.label)
            }
            return
        }
        let walk = skin.clips["profile-right"] != nil ? "profile-" : "walk-"
        let prefix = pose == skin.home ? "" : pose == "ledge" ? "card-" : pose + "-"
        if visitor {
            append(Step(key: "tilt"), 0, 0.90)
            append(Step(key: skin.seated ? "bounce" : walk + "right"), 0.90, 2.15)
        } else {
            append(Step(key: prefix + "tilt"), 0, before.isEmpty ? 2.80 : 1.65)
        }
        let begin = before.isEmpty ? (visitor ? 2.40 : 3.05) : (visitor ? 3.00 : 3.20)
        let end = visitor ? 6.90 : 7.15
        transitions(before, visitor ? 2.15 : 1.65, begin)
        if visitor && goal == "butterfly" {
            // The drawn butterfly leaves Clove's finger at 87% of this
            // clip. The independent moth carries on from that exact beat.
            append(Step(key: goal), begin, VisitScene.mothReleaseEnd)
            append(Step(key: "beaming"), VisitScene.mothReleaseEnd, 7.85)
        } else {
            append(Step(key: goal), begin, end)
        }
        transitions(after, end, visitor ? 7.85 : 8.60)
        if visitor {
            append(Step(key: "hello"), 7.85, 9.30)
            append(Step(key: skin.seated ? "bounce" : walk + "left"), 9.30, VisitScene.duration)
        } else {
            append(Step(key: prefix + "beaming"), after.isEmpty ? 7.85 : 8.60, VisitScene.duration)
        }
        guard cues.allSatisfy({ skin.clips[$0.step.key] != nil }) else { throw PetError("缺少访客动作 " + skin.label) }
    }

    func sample(at t: Double, rest: Playback) -> (Step, Int) {
        guard let cue = cues.first(where: { t >= $0.begin && t < $0.end }) else {
            // Interludes begin and end at the same joint, including the two sill glances.
            return (rest.step, 0)
        }
        let n = skin.clips[cue.step.key]!.frames
        let frame = min(n-1, Int(progress(t, cue.begin, cue.end) * Double(n)))
        return (cue.step, cue.step.reversed ? n-1-frame : frame)
    }

    func load(_ step: Step, at t: Double, from library: Library) throws -> Sheet {
        let index = cues.firstIndex(where: { t >= $0.begin && t < $0.end }) ?? -1
        if index != active || sheet == nil {
            sheet = try library.open(skin.clips[step.key]!)
            active = index
            if let next = cues.first(where: { $0.begin > t }) {
                library.prepare(skin.clips[next.step.key]!)
            }
        }
        return sheet!
    }
}

final class VisitScene {
    static let duration = 10.60
    static let mothReleaseEnd = 4.95
    static let mothHandoff = 2.40 + (mothReleaseEnd-2.40)*0.88
    let started: TimeInterval
    let story: VisitStory
    let guestID: String
    let host, guest: VisitRole
    let ownerRest, guestRest: Playback
    let side: CGFloat

    init(story: VisitStory, guestID: String, guestSkin: Skin, owner: Playback,
         at t: TimeInterval, side: CGFloat) throws {
        self.started = t
        self.story = story
        self.guestID = guestID
        self.side = side
        let sill = story.motion == .still
        let guestPose = sill ? "ledge" : guestSkin.home
        host = try VisitRole(skin: owner.skin, pose: owner.rest, goal: story.host, visitor: false, onSill: sill)
        guest = try VisitRole(skin: guestSkin, pose: guestPose, goal: story.guest, visitor: true, onSill: sill)
        var rest = owner
        rest.started -= t
        ownerRest = rest
        guestRest = Playback(guestSkin, fps: Int(owner.fps), at: 0, pose: guestPose)
    }

    func sample(_ role: VisitRole, look: String, at t: Double, library: Library) throws -> (Step, Int, Sheet) {
        let visitor = role === guest
        // The guest is already reflected when sitting on the right.
        let glance = Glance(started: visitor ? 4.80 : 4.95, left: !visitor && side < 0)
        if story.motion == .still, let frame = glance.frame(at: t) {
            return (Step(key: "ledge"), frame, try library.glance(look, pose: "ledge"))
        }
        let (step, frame) = role.sample(at: t, rest: visitor ? guestRest : ownerRest)
        return (step, frame, try role.load(step, at: t, from: library))
    }

    func drawings(at t: Double, layout: VisitLayout, library: Library, book: VisitBook) throws -> [VisitDrawing] {
        let (_, frame, sheet) = try sample(guest, look: guestID, at: t, library: library)
        let scale = layout.scale
        if story.motion == .still {
            let fade = ease(progress(t,0,0.78)) * (1-ease(progress(t,9.78,Self.duration)))
            let shift = 0.12*(1-fade)
            let box = layout.rect(layout.near+shift, 0.25+scale*0.25, scale)
            var items = [VisitDrawing(image: sheet.frame(frame), rect: box, alpha: fade, mirrored: side > 0,
                                      shelf: layout.needsShelf ? PetShelf(look: guestID) : nil)]
            let p = progress(t,8.60,10.05)
            if p > 0 && p < 1 {
                items.append(VisitDrawing(image: book.icons[story.icon]!, rect: layout.rect(layout.near*0.5,0.66+0.19*p,
                                                                                          0.13,cap:true), alpha: sin(.pi*p)))
            }
            return items
        }
        let entering = ease(progress(t, 0.90, 2.15))
        let exiting = ease(progress(t, 9.30, Self.duration))
        let walk = entering - exiting
        let near = layout.near
        let x = layout.far - (layout.far-near) * walk
        let reveal = 0.56 * ease(progress(t, 0, 0.45)) + 0.44 * ease(progress(t, 0.58, 0.94))
        let hop = guest.skin.seated ? 0.09 * abs(sin(2 * .pi * walk)) : 0.025 * sin(.pi * walk)
        let y = scale * (reveal - 1 + hop - 0.55 * ease(progress(t, 10.02, Self.duration)))
        let fade = progress(t, 0, 0.20) * (1-progress(t, 10.00, Self.duration))
        var items = [VisitDrawing(image: sheet.frame(frame), rect: layout.rect(x, y+scale/2, scale),
                                  alpha: fade, mirrored: side > 0)]
        func icon(_ id: String, _ x: Double, _ y: Double, _ width: Double, _ alpha: Double,
                  flip: Bool = false, squeeze: Double = 1) {
            guard alpha > 0, let image = book.icons[id] else { return }
            let r = layout.rect(x, y, width, cap: true)
            items.append(VisitDrawing(image: image, rect: r.insetBy(dx: round(r.width*(1-squeeze)/2), dy: 0),
                                      alpha: alpha, mirrored: flip))
        }
        if t < 1.2 {
            icon("spark", x-0.27*scale, (reveal-0.03)*scale, 0.11, sin(.pi*progress(t,0.18,1.02)))
        } else if t >= 7.75 {
            let p = progress(t,7.75,9.55)
            icon("heart", near*0.5, 0.72+0.26*p, 0.16, sin(.pi*p))
        }
        let start = story.id == "moth" ? Self.mothHandoff : 3.05
        guard t >= start, t < 7.10 else { return items }
        let f = progress(t, start, 7.10)
        let alpha = progress(f,0,0.09) * (1-progress(f,0.84,1))
        let gift = story.icon
        let hand = near - (story.id == "moth" ? 0.31 : 0.19)*scale
        let seated = ownerRest.skin.clips[story.host]?.from != "stand"
        switch story.motion {
        case .still: break
        case .flutter:
            let u = ease(progress(f,0.04,0.76))
            let landing = seated ? 0.86 : 1.00
            let dx = hand*(1-u) + 0.055*sin(6 * .pi * u)
            let dy = 0.50*scale*(1-u) + landing*u + 0.38*sin(.pi*u) + 0.035*sin(9 * .pi * u)
            let flap = gift == "moth" ? 0.52 + 0.48 * abs(cos(13 * .pi * f)) : 1.0
            icon(gift, dx, dy, 0.19, alpha, squeeze: flap)
            icon("spark", dx+0.12, dy-0.05, 0.076, alpha*abs(sin(7 * .pi*f)))
            if gift == "snow" {
                for j in 0..<3 {
                    let s = (f+Double(j)/3).truncatingRemainder(dividingBy: 1)
                    icon(gift, near*(0.25+Double(j)*0.25)+0.06*sin(9*s), 1.12-0.65*s,
                         0.09, alpha*sin(.pi*s))
                }
            }
        case .pass:
            let u = 0.5-0.5*cos(2 * .pi*f)
            let from = near - 0.24*scale
            let dx = from + (0.24-from)*u
            let dy = 0.395 + 0.46*sin(.pi*u)
            icon(gift, dx, dy, 0.21, alpha, flip: (side > 0) == (f < 0.5))
        case .rise:
            for j in 0..<3 {
                let u = progress(f, 0.20*Double(j), 0.60+0.20*Double(j))
                let dx = (j == 1 ? 0.30 : near-0.30*scale) + 0.065*sin(2 * .pi*u+Double(j))
                icon(gift, dx, 0.42+0.78*u, j == 0 ? 0.21 : 0.15, sin(.pi*u))
            }
        case .bounce:
            let arc = abs(sin(3 * .pi * f))
            icon(gift, near*0.50+0.055*cos(3 * .pi*f), 0.32+0.57*arc, 0.20, alpha)
            icon("spark", near*0.5-0.075, 0.26, 0.095, alpha*max(0, 1-arc*4))
        }
        return items
    }
}

// Relative units use the host's size. X grows into the free space and Y
// grows up from the host's feet. Keep the same side if the window moves.
struct VisitLayout {
    let host: CGRect
    let screen: CGRect
    let side: CGFloat
    let scale, near, far: CGFloat
    let needsShelf: Bool

    init(host: CGRect, screen: CGRect, side: CGFloat? = nil, support: CGRect? = nil) {
        self.host = host
        self.screen = screen
        let edge = support?.intersection(screen) ?? screen
        self.side = side ?? (host.midX < edge.midX ? 1 : -1)
        let room = (self.side > 0 ? screen.maxX-host.midX : host.midX-screen.minX)/host.width
        let seatRoom = (self.side > 0 ? edge.maxX-host.midX : host.midX-edge.minX)/host.width
        // On narrow windows use the original card ledge at the very same
        // height instead of moving the host or overlapping both silhouettes.
        needsShelf = support == nil || seatRoom < 0.79
        let sillScale = needsShelf ? 1 : min(1, (seatRoom-0.41)/0.66)
        scale = min(sillScale, max(0.45, (room-0.42)/0.98))
        near = 0.41 + 0.46*scale
        far = max(near, min(near+0.71*scale, room-0.5*scale))
    }

    var bounds: CGRect {
        let span = (far + 1.04) * host.width
        return CGRect(x: side > 0 ? host.minX : host.maxX-span, y: host.minY,
                      width: span, height: host.height*1.50).integral.intersection(screen)
    }

    func rect(_ x: CGFloat, _ y: CGFloat, _ width: CGFloat, cap: Bool = false) -> CGRect {
        let w = max(2, round(width*host.width))
        let left = host.midX + x * host.width * side - w/2
        let bottom = host.minY + y * host.height - w/2
        return CGRect(x: round(left), y: round(cap ? min(screen.maxY-w,bottom) : bottom), width: w, height: w)
    }
}

struct VisitDrawing {
    let image: CGImage
    let rect: CGRect
    var alpha: CGFloat = 1
    var mirrored = false
    var bubble: Int?
    var shelf: PetShelf?

    func hit(_ point: CGPoint) -> Int? {
        guard let bubble, alpha >= 0.45,
              hypot(point.x-rect.midX, point.y-rect.midY) < 0.46*rect.width else { return nil }
        return bubble
    }
}

struct SoapBubbles {
    static let gestures = ["bubble", "sit-bubble", "card-bubble"]
    private var popped = [Int:Double]()

    mutating func pop(_ id: Int, at fraction: Double) {
        if popped[id] == nil { popped[id] = fraction }
    }

    func drawings(at fraction: Double, layout: VisitLayout, book: VisitBook) -> [VisitDrawing] {
        var items: [VisitDrawing] = []
        for i in 0..<3 {
            let f = progress(fraction, 0.22+0.12*Double(i), 0.74+0.12*Double(i))
            guard f > 0 && f < 1 else { continue }
            let x = 0.18 + [0.58,0.79,0.55][i]*sqrt(f) + 0.045*sin(8*f+Double(i))
            let y = 0.48+0.82*f
            if let start = popped[i] {
                let age = progress(fraction, start, start+0.085)
                if age < 1 {
                    items.append(VisitDrawing(image: book.icons["spark"]!, rect: layout.rect(x,y,0.15+0.12*age,cap:true),
                                              alpha: 1-age))
                }
            } else {
                let alpha = progress(f,0,0.13)*(1-progress(f,0.80,1))
                let diameter = [0.20,0.17,0.22][i]*(0.4+0.6*ease(progress(f,0,0.25)))
                let rect = layout.rect(x,y,diameter,cap:true)
                items.append(VisitDrawing(image: book.icons["bubble"]!, rect: rect, alpha: alpha,
                                          bubble: x > 0.38 ? i : nil))
            }
        }
        return items
    }
}

// This layer is only a couple of sprite widths wide. Visitors and props
// always pass clicks through. A bubble accepts a click only over its disc.
@MainActor
final class VisitLayer: NSView {
    private let overlay = NSPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel],
                                  backing: .buffered, defer: false)
    private(set) var items: [VisitDrawing] = []
    var onPop: ((Int) -> Void)?
    var visible: Bool { overlay.isVisible }
    var transparent: Bool { overlay.ignoresMouseEvents }
    override var isOpaque: Bool { false }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }

    init() {
        super.init(frame: .zero)
        overlay.isReleasedWhenClosed = false
        overlay.isOpaque = false
        overlay.hasShadow = false
        overlay.backgroundColor = .clear
        overlay.hidesOnDeactivate = false
        overlay.isMovable = false
        overlay.ignoresMouseEvents = true
        wantsLayer = true
    }
    required init?(coder: NSCoder) { fatalError() }

    override func draw(_ dirtyRect: NSRect) {
        guard let g = NSGraphicsContext.current?.cgContext else { return }
        g.clear(bounds)
        g.setShouldAntialias(false)
        g.interpolationQuality = .none
        g.translateBy(x: -overlay.frame.minX, y: -overlay.frame.minY)
        for item in items where item.alpha > 0 {
            g.saveGState()
            g.setAlpha(item.alpha)
            item.shelf?.draw(in: item.rect, width: 53, context: g)
            if item.mirrored {
                g.translateBy(x: 2*item.rect.midX, y: 0)
                g.scaleBy(x: -1, y: 1)
            }
            g.draw(item.image, in: item.rect)
            g.restoreGState()
        }
    }

    func hitBubble(at point: CGPoint) -> Int? {
        for item in items.reversed() {
            if let id = item.hit(point) { return id }
        }
        return nil
    }
    override func mouseDown(with event: NSEvent) {
        if let id = hitBubble(at: overlay.convertPoint(toScreen: event.locationInWindow)) {
            overlay.ignoresMouseEvents = true
            onPop?(id)
        }
    }

    func show(_ items: [VisitDrawing], in rect: CGRect, on parent: NSPanel, testing: Bool) {
        guard !items.isEmpty, !rect.isEmpty, !rect.isNull else { dismiss(); return }
        self.items = items
        if overlay.parent == nil {
            overlay.level = parent.level
            overlay.collectionBehavior = parent.collectionBehavior
            overlay.alphaValue = testing ? 0 : 1
            overlay.contentView = self
        }
        if overlay.frame != rect { overlay.setFrame(rect, display: false) }
        if overlay.parent == nil { parent.addChildWindow(overlay, ordered: .above) }
        let through = testing || hitBubble(at: NSEvent.mouseLocation) == nil
        if overlay.ignoresMouseEvents != through { overlay.ignoresMouseEvents = through }
        needsDisplay = true
    }

    func dismiss() {
        guard let parent = overlay.parent else { return }
        overlay.ignoresMouseEvents = true
        parent.removeChildWindow(overlay)
        overlay.orderOut(nil)
        overlay.contentView = nil
        items.removeAll()
    }
}

func auditVisits(_ library: Library) throws {
    let book = try VisitBook(library)
    let looks = library.index.looks
    let named = book.stories.filter { $0.visitor != "*" }.map(\.visitor)
    guard Set(named) == Set(looks), named.count == looks.count, book.stories.count == named.count + 5,
          book.stories.filter({ $0.motion == .still }).map(\.id) == ["sill"],
          Set(book.stories.map(\.id)).count == book.stories.count else { throw PetError("串门剧情不完整") }
    var routes = 0
    for host in looks {
        let skin = library.index.skins[host]!
        var schedule = VisitSchedule(at: 0)
        guard (300...600).contains(schedule.due) else { throw PetError("串门初次间隔错误") }
        guard let (_, still) = schedule.reserve(at: 1, host: host, looks: looks, stories: book.stories, onSill: true),
              still.id == "sill" else { throw PetError("窗边故事缺失") }
        var lastGuest = "", lastStory = ""
        for turn in 0..<100 {
            let t = schedule.due
            guard let (guest, story) = schedule.reserve(at: t, host: host, looks: looks, stories: book.stories),
                  guest != host, guest != lastGuest, story.id != lastStory, story.motion != .still,
                  (1200...2400).contains(schedule.due-t),
                  (guest == (host == "clove" ? "classic" : "clove")) == turn.isMultiple(of: 2) else {
                throw PetError("访客或间隔重复")
            }
            if turn == 0 && (story.id != (host == "clove" ? "shark" : "moth")) {
                throw PetError("第一次串门角色错误")
            }
            lastGuest = guest
            lastStory = story.id
        }
        for id in looks where id != host {
            let other = library.index.skins[id]!
            for story in book.stories where story.visitor == id || story.visitor == "*" {
                for pose in skin.poses where (pose == "ledge") == (story.motion == .still) {
                    let owner = Playback(skin, fps: library.index.fps, at: 0, pose: pose)
                    let scene = try VisitScene(story: story, guestID: id, guestSkin: other,
                                               owner: owner, at: 0, side: 1)
                    guard scene.host.sample(at: 4, rest: owner).0.key == story.host,
                          scene.guest.sample(at: 4, rest: scene.guestRest).0.key == story.guest,
                          scene.host.sample(at: 9, rest: owner).0.key.hasSuffix("beaming"),
                          scene.host.sample(at: VisitScene.duration, rest: owner).0.key == pose,
                          scene.guest.sample(at: 9, rest: scene.guestRest).0.key ==
                              (story.motion == .still ? "card-beaming" : "hello") else {
                        throw PetError("串门时序错误 " + story.id)
                    }
                    routes += 1
                }
            }
        }
    }
    let prior = try JSONEncoder().encode(PetOptions())
    var settings = try JSONDecoder().decode(PetOptions.self, from: prior)
    guard settings.visitorsEnabled else { throw PetError("首次串门设置错误") }
    settings.visitorsEnabled = false
    let saved = try JSONDecoder().decode(PetOptions.self, from: JSONEncoder().encode(settings))
    guard !saved.visitorsEnabled else { throw PetError("串门偏好保存失败") }
    print("Visits OK  \(routes) pose routes, \(book.stories.count) stories, interruptions, scheduling and preferences")
}
