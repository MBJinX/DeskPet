import AppKit
import QuartzCore
import ImageIO

struct PetShelf {
    let look: String
    private var trim: (stripe: Int, face: Int, edge: Int, glint: Int) {
        switch look {
        case "elf": return (0xffce57,0x257277,0x164450,0xb8fff0)
        case "heartseeker": return (0xffe4e8,0xda4779,0x8f3460,0xffa6ae)
        case "star": return (0xffed9e,0xb267ce,0x62388f,0xffd1f3)
        case "crimson": return (0xffe2c1,0xb0324f,0x632946,0xff8b76)
        case "firecracker": return (0xffda67,0xdb482b,0x84283a,0xffb776)
        case "clove": return (0x9efae7,0x9b6cc9,0x533b84,0xf8b7ed)
        default: return (0x7bf8ff,0x554c88,0x3a315e,0xaea6ff)
        }
    }
    func draw(in bounds: CGRect, width shelfWidth: Int, context g: CGContext) {
        if shelfWidth > 0 {
            // The short platform is behind the seat, not part of the hit
            // mask. The transparent space around the boots remains usable.
            g.saveGState()
            g.translateBy(x: bounds.minX, y: bounds.minY)
            g.scaleBy(x: bounds.width/160, y: bounds.height/160)
            func pixels(_ x: Int, _ y: Int, _ w: Int, _ h: Int, _ rgb: Int) {
                g.setFillColor(red: CGFloat(rgb >> 16)/255, green: CGFloat((rgb >> 8) & 255)/255,
                               blue: CGFloat(rgb & 255)/255, alpha: 1)
                g.fill(CGRect(x: x,y: 160-y-h,width: w,height: h))
            }
            let colors = trim, ink = 0x21173d
            for y in 117..<120 {
                let span = min(shelfWidth - 2, 23) - (120-y)
                if span > 0 { pixels(80-span, y, span*2, 1, ink) }
                if span > 1 && y > 117 { pixels(81-span, y, span*2-2, 1, y == 118 ? colors.face : colors.edge) }
            }
            for row in 0...10 {
                let span = shelfWidth - [3,1,0,0,0,0,0,0,0,2,3][row]
                guard span > 0 else { continue }
                let y = 120 + row
                pixels(80-span, y, 2*span, 1, ink)
                guard row > 0, row < 10, span > 1 else { continue }
                let tone = row == 1 ? colors.stripe : row == 2 ? 0xfff6db :
                    (row == 3 || row >= 8 ? colors.edge : colors.face)
                pixels(81-span, y, 2*span-2, 1, tone)
                for sign in [-1,1] {
                    func accent(_ offset: Int, _ length: Int, _ rgb: Int) {
                        let n = min(length, span-offset)
                        guard n > 0 else { return }
                        pixels(sign < 0 ? 80-span+offset : 80+span-offset-n, y, n, 1, rgb)
                    }
                    if row >= 5 && row < 7 { accent(3, 3, 0xffce57) }
                    if row == 5 { accent(8, 8, colors.glint) }
                }
            }
            g.restoreGState()
        }
    }
}

@MainActor
private final class PetView: NSView {
    var mirroredCel = false { didSet { if oldValue != mirroredCel { needsDisplay = true } } }
    var shelfWidth = 0 { didSet { if oldValue != shelfWidth { needsDisplay = true } } }
    var shelf: Bool { shelfWidth > 0 }
    var look = "" { didSet { if oldValue != look { needsDisplay = true } } }
    weak var owner: Pet?
    var cel: CGImage? { didSet { needsDisplay = true } }
    override var isOpaque: Bool { false }
    override func draw(_ dirtyRect: NSRect) {
        guard let g = NSGraphicsContext.current?.cgContext else { return }
        g.clear(bounds)
        g.setShouldAntialias(false)
        g.interpolationQuality = .none
        if shelf { PetShelf(look: look).draw(in: bounds, width: shelfWidth, context: g) }
        g.setBlendMode(shelf ? .normal : .copy)
        if mirroredCel { g.translateBy(x:bounds.width,y:0);g.scaleBy(x:-1,y:1) }
        if let cel { g.draw(cel, in: bounds) }
    }
    override func acceptsFirstMouse(for event: NSEvent?) -> Bool { true }
    override func mouseDown(with event: NSEvent) {
        if event.modifierFlags.contains(.control) { rightMouseDown(with: event); return }
        owner?.press(event)
    }
    override func mouseDragged(with event: NSEvent) { owner?.drag() }
    override func mouseUp(with event: NSEvent) { owner?.release(event) }
    override func rightMouseDown(with event: NSEvent) {
        guard let owner = owner else { return }
        if event.modifierFlags.contains(.option) {
            NSMenu.popUpContextMenu(owner.makeMenu(), with: event, for: self)
        } else { owner.toggleControls() }
    }
}

// A separate non-interactive layer lets particles leave the 160 px drawing.
// Only this small floating strip is transparent to pointer events.
@MainActor
private final class LightView: NSView {
    var lines = [Int]()
    var palette = [CGColor]()
    override var isOpaque: Bool { false }
    override var isFlipped: Bool { true }
    override func draw(_ dirty: NSRect) {
        guard let g = NSGraphicsContext.current?.cgContext else {return}
        g.clear(bounds)
        g.setShouldAntialias(false)
        g.scaleBy(x:bounds.width/320,y:bounds.height/208)
        var last = -1
        for v in lines {
            let c=v >> 22
            guard palette.indices.contains(c) else {continue}
            if c != last {g.setFillColor(palette[c]); last = c}
            g.fill(CGRect(x:v&511,y:(v >> 9)&255,width:(v >> 17)&31,height:1))
        }
    }
}
private extension CGRect {
    var center: CGPoint { CGPoint(x: midX, y: midY) }
    func within(_ bounds: CGRect) -> CGPoint {
        CGPoint(x: max(bounds.minX, min(minX, bounds.maxX - width)),
                y: max(bounds.minY, min(minY, bounds.maxY - height)))
    }
}

private struct Press {
    var point: NSPoint
    var origin: NSPoint
    var local: NSPoint
    var moved = false
    var restore: String?
    let down = CACurrentMediaTime()
}

// Use only geometry, stacking and a temporary window ID. AppKit's
// global Y axis starts at the bottom of the primary display, Quartz's at
// the top of that same display, even for screens above or to the left.
private struct WindowEdge {
    let frame: CGRect
    let layer: Int
    var number: CGWindowID = 0

    static func appKit(_ quartz: CGRect, primaryTop: CGFloat) -> CGRect {
        CGRect(x: quartz.minX, y: primaryTop-quartz.maxY, width: quartz.width, height: quartz.height)
    }
    static func decode(_ row: [String: Any], primaryTop: CGFloat) -> WindowEdge? {
        guard row[kCGWindowIsOnscreen as String] as? Bool == true,
              let id = row[kCGWindowNumber as String] as? NSNumber,
              let level = row[kCGWindowLayer as String] as? Int, level >= 0,
              let raw = row[kCGWindowBounds as String] as? NSDictionary,
              let box = CGRect(dictionaryRepresentation: raw), !box.isEmpty,
              box.width.isFinite, box.height.isFinite, box.minX.isFinite, box.minY.isFinite else { return nil }
        return WindowEdge(frame: appKit(box, primaryTop: primaryTop), layer: level, number: id.uint32Value)
    }
    static func below(_ panel: Int, primaryTop: CGFloat) -> [WindowEdge] {
        guard panel > 0,
              let rows = CGWindowListCopyWindowInfo([.optionOnScreenBelowWindow, .excludeDesktopElements],
                                                     CGWindowID(panel)) as? [[String: Any]] else { return [] }
        return rows.compactMap { decode($0, primaryTop: primaryTop) }
    }
    static func live(_ number: CGWindowID, primaryTop: CGFloat) -> WindowEdge? {
        guard number != 0, let rows = CGWindowListCopyWindowInfo(.optionIncludingWindow, number) as? [[String: Any]],
              let row = rows.first, let info = decode(row, primaryTop: primaryTop),
              info.number == number, info.layer == 0 else { return nil }
        return info
    }
}

private enum SeatEdge: Equatable {
    case shelf
    case window(CGRect, CGWindowID = 0)

    func position(_ pet: CGRect, in area: CGRect) -> CGPoint? {
        let side = pet.width
        guard side > 0, min(area.width, area.height) >= side else { return nil }
        var origin = pet.within(area)
        if case let .window(frame, _) = self {
            // The ledge artwork rests at native row 120 of 160. All 40
            // pixels below it remain visible and in front of the window.
            origin.y = frame.maxY - 0.25 * side
            let support = side * 0.21 + 7
            guard origin.y >= area.minY, origin.y+side <= area.maxY,
                  frame.width >= max(86, support*2), frame.height >= max(44, side*0.25),
                  origin.x + side/2 - support >= frame.minX,
                  origin.x + side/2 + support <= frame.maxX else { return nil }
        } else {
            origin.y = area.minY
        }
        return origin
    }

    static func pick(pet: CGRect, at cursor: CGPoint, in area: CGRect,
                     windows: () -> [WindowEdge]) -> SeatEdge? {
        let s = pet.width
        guard min(area.width, area.height) >= s, s > 0 else { return nil }
        let range = max(12, min(26, s * 0.12))
        if pet.minY <= area.minY + range { return .shelf }
        var nearest: SeatEdge?
        var best = CGFloat.infinity
        var above: [CGRect] = []
        // The Window Server supplies the rectangles front to back. A
        // smaller dialog can hide a ledge even if it cannot support one.
        for item in windows() where item.frame.intersects(area) {
            let frame = item.frame
            defer { above.append(frame) }
            guard item.layer == 0 else { continue }
            let edge = SeatEdge.window(frame,item.number)
            guard let pos = edge.position(pet, in: area) else { continue }
            let top = frame.maxY
            let line = abs(pet.minY + s*0.25 - top)
            let feet = abs(pet.minY + s*0.045 - top)
            let pointer = abs(cursor.y-top)
            guard line <= range || feet <= range || (pointer <= 12 && (frame.minX...frame.maxX).contains(cursor.x)) else { continue }
            let score = min(line, feet+4, pointer+6)
            let visible = CGRect(x: pos.x + s*0.28, y: top - max(s*0.15, 14),
                                 width: s*0.44, height: max(s*0.15, 14)+4)
            guard score < best, !above.contains(where: { $0.intersects(visible) }) else { continue }
            nearest = edge
            best = score
        }
        return nearest
    }
}

private struct Perch {
    var edge: SeatEdge
    let restore: String
    let fraction: CGFloat

    init(edge: SeatEdge, restore: String, centerX: CGFloat) {
        self.edge = edge
        self.restore = restore
        if case let .window(frame, _) = edge { fraction = (centerX-frame.minX)/frame.width }
        else { fraction = 0.5 }
    }
}

@MainActor
final class Pet: NSObject, NSApplicationDelegate, NSMenuDelegate {
    private let library: Library
    private var name: String
    private var play: Playback
    private var sheet: Sheet
    private var currentCell = -1
    private var touchFrame = -1
    private var touchKey = ""
    private let sprite = PetView()
    private let panel = NSPanel(contentRect: .zero, styleMask: [.borderless, .nonactivatingPanel],
                                backing: .buffered, defer: false)
    private var item: NSStatusItem?
    private var menuCels = [String: NSImage]()
    private var timer: Timer?
    private var manualPause = false
    private var hidden = false
    private var pausedAt: TimeInterval?
    private var options = PetOptions()
    private var controls: ActionPanel?
    private var fullscreen = false
    private var fullscreenTimer: Timer?
    private var concealed: Bool { hidden || (options.hideFullscreen && fullscreen) }
    private var idle = IdleSchedule()
    private var moments = QuietMoments(at: CACurrentMediaTime())
    private var glance: Glance?
    private var pendingGlance: Bool?
    private let book: VisitBook
    private var visits = VisitSchedule(at: CACurrentMediaTime())
    private var visit: VisitScene?
    private var visitStep: Step?
    private var invited: String?
    private let visitLayer = VisitLayer()
    private var bubbles = SoapBubbles()
    private lazy var chimes: [NSSound] = (0...2).compactMap { n in
        guard let url = Bundle.main.url(forResource: "swirl" + String(n), withExtension: "wav")
            else { return nil }
        return NSSound(contentsOf: url, byReference: false)
    }
    private var perch: Perch?
    private var nextWindowCheck: TimeInterval = 0
    private var reactions = Reactions()
    private var menuVisible = false
    private var pointer: Press?
    private var taps = 0
    private var clickTimer: Timer?
    private var touch = CGPoint.zero
    private let lights = LightView()
    private let trail = NSPanel(contentRect:.zero,styleMask:[.borderless,.nonactivatingPanel],backing:.buffered,defer:false)
    private var flying = false
    private var landing = false
    private var walkAnchor = CGPoint.zero
    private var walkLimits = CGRect.zero
    private var interruptedMove: (from: CGPoint, to: CGPoint)?
    private let testing: Bool
    static let sizes: [Int] = [80, 120, 160, 200, 240, 320]
    private struct SavedPosition: Codable {
        let look, pose: String
        let x, y: CGFloat
        let side: Int
        let automatic: Bool
    }
    private static func previousPosition(testing: Bool) -> SavedPosition? {
        guard !testing, let data = UserDefaults.standard.data(forKey: "petPlacement") else { return nil }
        return decodePosition(data)
    }
    private static func decodePosition(_ data: Data) -> SavedPosition? {
        guard let saved = try? JSONDecoder().decode(SavedPosition.self, from: data),
              saved.x.isFinite, saved.y.isFinite, sizes.contains(saved.side) else { return nil }
        return saved
    }
    // The live window ID and the middle of a flight are deliberately
    // transient. Store the underlying pose and the point of departure.
    private func positionData() -> Data? {
        guard !play.changing, pointer == nil, size > 0 else { return nil }
        let base = flying || play.clip.path != nil || play.clip.light != nil ? walkAnchor : panel.frame.origin
        let pose = play.rest == "ledge" ? perch.map { play.skin.freePose($0.restore) } ?? play.rest : play.rest
        let saved = SavedPosition(look:name, pose:pose, x:base.x, y:base.y,
                                  side:Int(size.rounded()), automatic:options.automatic)
        return try? JSONEncoder().encode(saved)
    }
    private func savePosition() {
        guard !testing, let data = positionData() else { return }
        UserDefaults.standard.set(data, forKey: "petPlacement")
    }

    init(_ library: Library, testing: Bool) throws {
        let saved = Self.previousPosition(testing:testing)
        let name = saved.flatMap { library.index.skins[$0.look] != nil ? $0.look : nil } ?? library.index.looks[0]
        let skin = library.index.skins[name]!
        self.name = name
        self.library = library
        self.book = try VisitBook(library)
        let initial = Playback(skin, fps: library.index.fps, at: CACurrentMediaTime(),
                               pose:saved?.look == name ? saved?.pose : nil)
        self.play = initial
        self.sheet = try library.open(initial.clip)
        self.testing = testing
        if !testing { options = .load(.standard, automatic: saved?.automatic ?? true) }
        super.init()
    }

    private var now: TimeInterval { pausedAt ?? CACurrentMediaTime() }
    private var size: CGFloat { panel.frame.width }
    private var cellSize: CGFloat { CGFloat(library.index.size) }
    private var homeScreen: NSScreen? { NSScreen.screens.first ?? NSScreen.main }

    func applicationDidFinishLaunching(_ notification: Notification) {
        panel.title = "金克丝与 Clove"
        panel.backgroundColor = .clear
        panel.isOpaque = false
        panel.hasShadow = false
        panel.isReleasedWhenClosed = false
        panel.hidesOnDeactivate = false
        panel.isFloatingPanel = true
        panel.level = options.alwaysOnTop ? .floating : .normal
        panel.collectionBehavior = [.canJoinAllSpaces, .stationary, .ignoresCycle, .fullScreenAuxiliary]
        panel.isMovable = false
        panel.ignoresMouseEvents = true
        trail.isReleasedWhenClosed=false
        trail.isOpaque=false;trail.backgroundColor = .clear;trail.hasShadow=false
        trail.hidesOnDeactivate=false;trail.ignoresMouseEvents=true
        trail.level=panel.level;trail.collectionBehavior=panel.collectionBehavior
        trail.contentView=lights;lights.wantsLayer=true
        if testing {trail.alphaValue=0}
        sprite.owner = self
        visitLayer.onPop = { [weak self] id in self?.popBubble(id) }
        sprite.wantsLayer = true
        sprite.layer?.magnificationFilter = .nearest
        sprite.layer?.minificationFilter = .nearest
        panel.contentView = sprite
        if let saved = Self.previousPosition(testing:testing) {
            panel.setFrame(CGRect(x:saved.x, y:saved.y, width:CGFloat(saved.side), height:CGFloat(saved.side)), display:false)
            if NSScreen.screens.contains(where: { $0.visibleFrame.contains(panel.frame.center) }) { bringOnscreen() }
            else { resetPosition() }
        } else {
            panel.setContentSize(NSSize(width: 160, height: 160))
            resetPosition()
        }
        if testing { panel.alphaValue = 0 }
        else {
            let status = NSStatusBar.system.statusItem(withLength: NSStatusItem.squareLength)
            status.button?.image = heartIcon()
            status.button?.toolTip = "金克丝与 Clove · 单击找回，右键选动作"
            status.button?.target = self
            status.button?.action = #selector(statusPressed)
            status.button?.sendAction(on: [.leftMouseUp, .rightMouseUp])
            item = status
        }
        panel.orderFrontRegardless()
        play.started = CACurrentMediaTime()
        restartClock()
        idle.arrive(play.rest, at: now, pace: options.pace)
        monitorFullscreen()
        refresh()
        if testing { checkUI() }
    }

    func applicationDidChangeScreenParameters(_ notification: Notification) {
        guard pointer == nil else { return }
        stopGlance()
        endVisit()
        visitLayer.dismiss()
        stopMotion()
        bringOnscreen()
        renewPerch()
        resetWalk(at: now)
        paintLights(currentCell)
    }
    func applicationShouldHandleReopen(_ sender: NSApplication, hasVisibleWindows flag: Bool) -> Bool {
        recover()
        return true
    }
    func applicationWillTerminate(_ notification: Notification) {
        savePosition()
        visitLayer.dismiss()
        fullscreenTimer?.invalidate()
        controls?.close()
        timer?.invalidate()
        clickTimer?.invalidate()
        if let item = item { NSStatusBar.system.removeStatusItem(item) }
    }

    private func closestScreen(to point: CGPoint) -> NSScreen? {
        func distance(_ s: NSScreen) -> CGFloat {
            let r = s.frame
            return hypot(point.x - min(max(point.x, r.minX), r.maxX),
                         point.y - min(max(point.y, r.minY), r.maxY))
        }
        return NSScreen.screens.min { distance($0) < distance($1) }
    }
    private func bringOnscreen(near point: CGPoint? = nil) {
        guard let s = closestScreen(to: point ?? panel.frame.center) else { return }
        panel.setFrameOrigin(panel.frame.within(s.visibleFrame))
    }
    private func stopMotion() {
        guard flying || play.clip.path != nil || play.clip.light != nil || play.travel != .zero else { return }
        // A manual move owns the new anchor. Keep the visible drawing
        // and its exit cels, dropping only the trip back to the old one.
        if !play.changing { settle(play.rest) }
        interruptedMove = nil
        delayAmbient()
    }
    private func resetPosition() {
        endVisit()
        stopMotion()
        unseat()
        guard let rect = homeScreen?.visibleFrame else { return }
        let steps = library.index.skins.values.flatMap { $0.clips.values }
        let right = max(34, 6 + (steps.compactMap { $0.travelX }.max() ?? 0) * size / cellSize)
        let down = max(6, 6 + (steps.compactMap { $0.travelY }.max() ?? 0) * size / cellSize)
        panel.setFrameOrigin(CGPoint(x: round(rect.maxX - size - right), y: round(rect.minY + down)))
        bringOnscreen()
        resetWalk(at: now)
    }
    private func resize(_ value: CGFloat) {
        endVisit()
        stopMotion()
        let r = panel.frame
        let new = NSRect(x: round(r.midX - value / 2), y: round(r.minY + (size - value) * 7 / cellSize),
                         width: value, height: value)
        panel.setFrame(new, display: true)
        bringOnscreen(near: r.center)
        renewPerch()
        resetWalk(at: now)
        sprite.needsDisplay = true
        paintLights(currentCell)
    }

    private func restartClock() {
        timer?.invalidate()
        timer = nil
        if concealed { return }
        // A little scheduling room avoids missed cels when a timer ticks on
        // either side of an exact 1/48 second boundary. The film clock is 48 Hz.
        let hz = manualPause ? 24 : max(60, library.index.fps)
        let t = Timer(timeInterval: 1.0 / Double(hz), target: self, selector: #selector(refresh),
                      userInfo: nil, repeats: true)
        t.tolerance = 0.0005
        RunLoop.main.add(t, forMode: .common)
        timer = t
    }
    private func adjustClock() {
        let t = CACurrentMediaTime()
        if concealed || manualPause {
            stopGlance()
            endVisit()
            visitLayer.dismiss()
            if pausedAt == nil { pausedAt = t }
        } else if let since = pausedAt {
            play.started += t - since
            idle.resume(after: t - since)
            moments.resume(after: t - since)
            visits.due += t - since
            pausedAt = nil
            delayAmbient()
        }
        restartClock()
    }
    private func show(_ value: Bool) {
        hidden = !value
        syncVisibility()
    }
    private func syncVisibility() {
        if concealed { clearLights(); panel.orderOut(nil) }
        else { panel.orderFrontRegardless(); paintLights(currentCell) }
        adjustClock()
        updateControls()
    }
    private func monitorFullscreen() {
        fullscreenTimer?.invalidate()
        fullscreenTimer = nil
        guard !testing else { return }
        let timer = Timer(timeInterval: 0.8, target: self, selector: #selector(checkFullscreen),
                          userInfo: nil, repeats: true)
        timer.tolerance = 0.15
        RunLoop.main.add(timer, forMode: .common)
        fullscreenTimer = timer
        checkFullscreen()
    }
    @objc private func checkFullscreen() {
        guard !testing, pointer == nil, !hidden else { return }
        // Match the foreground app's window geometry on the pet's display.
        // Window titles and screen pixels are not needed.
        var covered = false
        if let main = homeScreen, let screen = closestScreen(to: panel.frame.center),
           let front = NSWorkspace.shared.frontmostApplication, front.processIdentifier != getpid(),
           let rows = CGWindowListCopyWindowInfo([.optionOnScreenOnly, .excludeDesktopElements],
                                                 kCGNullWindowID) as? [[String:Any]] {
            covered = rows.contains { row in
                guard row[kCGWindowOwnerPID as String] as? Int32 == front.processIdentifier,
                      let win = WindowEdge.decode(row, primaryTop: main.frame.maxY),
                      win.layer == 0 else { return false }
                return win.frame.contains(screen.frame.insetBy(dx: 1, dy: 1))
            }
        }
        if fullscreen != covered {
            fullscreen = covered
            if covered { stopGlance(); endVisit(); visitLayer.dismiss() }
            if options.hideFullscreen { syncVisibility() } else { updateControls() }
        }
    }
    private func recover() {
        touched()
        options.passThrough = false
        fullscreen = false
        show(true)
        resetPosition()
        refresh()
        saveOptions()
    }
    private func delayAmbient() { idle.delayAction(now, options.pace) }

    private func stopAmbient() {
        guard play.playingAmbient else { return }
        let t = now
        let prior = play.step.key
        play.interruptAmbient(at: t, displayed: currentCell)
        idle.reschedule(t, options.pace)
        afterRequest(from: prior, at: t)
    }
    private func ambient(at t: TimeInterval) {
        guard options.automatic, visit == nil, glance == nil, pendingGlance == nil, !manualPause, !concealed, !menuVisible,
              pointer == nil, clickTimer == nil, play.atRest else { return }
        let prior = play.step.key
        if canReceiveFriend && controls == nil,
           let nap = moments.nap(at: t, skin: play.skin, pose: play.rest, options: options) {
            play.startAmbient(nap, at: t, displayed: currentCell)
            idle.reschedule(t, options.pace)
            afterRequest(from: prior, at: t)
            return
        }
        guard t >= idle.actionAt || (options.autoPose && t >= idle.poseAt) else { return }
        let others = controls == nil && options.autoLook ? library.index.looks.filter { $0 != name } : []
        let pinned = perch != nil && perch?.edge != .shelf
        guard let cue = idle.next(at: t, skin: play.skin, pose: play.rest, options: options,
                                  onWindow: pinned, attached: perch != nil, otherLooks: others) else { return }
        switch cue {
        case .look(let target): switchSkin(target); return
        case .pose(let target):
            clearPerch()
            play.startAmbient(target, at: t, displayed: currentCell)
        case .action(let id): play.startAmbient(id, at: t, displayed: currentCell)
        }
        if play.playingAmbient { afterRequest(from: prior, at: t) }
    }

    private func beginStep(at t: TimeInterval) {
        interruptedMove = nil
        glance = nil
        if perch != nil && !play.changing && play.rest != "ledge" &&
            play.clip.from != "ledge" && play.clip.to != "ledge" { clearPerch() }
        if landing && play.atRest { landing = false }
        if play.step.key == "lift" && pointer?.moved == true { play.dragging = true }
        bubbles = SoapBubbles()
        visitLayer.dismiss()
        do { sheet = try library.open(play.clip) }
        catch {
            timer?.invalidate()
            if testing { fputs("UI check failed: \(error)\n", stderr); exit(1) }
            NSAlert(error: error).runModal()
            NSApp.terminate(nil)
            return
        }
        currentCell = -1
        flying = play.clip.air != nil
        sprite.look = name
        lights.palette = (play.clip.colors ?? []).map { rgb in
            CGColor(red:CGFloat(rgb >> 16)/255,green:CGFloat((rgb >> 8)&255)/255,blue:CGFloat(rgb&255)/255,alpha:1)
        }
        resetWalk(at: play.started)
        library.prepare(play)
        render(at: t)
        updateControls()
    }
    private func afterRequest(from prior: String, at t: TimeInterval) {
        if play.step.key != prior {
            beginStep(at: t)
            return
        }
        if play.retiring && play.started == t {
            if flying || play.clip.path != nil || play.clip.light != nil {
                var target = walkAnchor
                if landing && prior == "parachute" { target.y = walkLimits.minY }
                interruptedMove = (panel.frame.origin, target)
                clearLights()
            }
            visitLayer.dismiss()
        }
        library.prepare(play)
    }
    private func perform(_ id: String, returningTo pose: String? = nil) {
        guard !play.changing, let clip = play.skin.clips[id] else { return }
        invited = nil
        stopGlance()
        endVisit()
        if manualPause { manualPause = false; adjustClock() }
        if hidden { show(true) }
        let destination = clip.travel(id) != .zero && pose == "ledge" ? perch.map { play.skin.freePose($0.restore) } ?? pose : pose
        let endPose = clip.kind == .pose ? id : (destination ?? clip.to)
        // Keep a real window as support through the stand-up cels. A
        // reversal during this turn can still sit down on that window.
        if endPose != "ledge" && windowSupport == nil { perch = nil }
        let t = now
        delayAmbient()
        idle.poseAt = 0
        if play.skin.clips[id]?.kind == .action { reactions.last = id }
        let prior = play.step.key
        play.request(id, at: t, returnTo: destination, displayed: currentCell)
        afterRequest(from: prior, at: t)
        if clip.kind == .pose {
            if play.atRest { idle.arrive(play.rest, at: t, pace: options.pace) }
            savePosition()
        }
        updateControls()
    }
    private func quick(_ kind: Choice, pose: String) {
        guard !play.changing else { return }
        if let key = reactions.pick(kind, skin: play.skin, pose: pose) { perform(key, returningTo: pose) }
    }
    private func switchSkin(_ key: String) {
        guard !play.changing, !play.dragging, pointer == nil, key != name,
              let target = library.index.skins[key] else { return }
        invited = nil
        stopGlance()
        endVisit()
        cancelClicks()
        if manualPause { manualPause = false; adjustClock() }
        if hidden { show(true) }
        if !target.canPerch { clearPerch() }
        guard let effect = library.index.swaps?[name + "-" + key], effect.target == key else {
            resetSkin(key)
            return
        }
        let t = now
        let prior = play.step.key
        play.change(effect, to: target, at: t, displayed: currentCell)
        updateControls()
        delayAmbient()
        afterRequest(from: prior, at: t)
    }
    private func resetSkin(_ key: String) {
        guard let skin = library.index.skins[key] else { return }
        invited = nil
        stopGlance()
        endVisit()
        cancelClicks()
        clearPerch()
        name = key
        reactions = Reactions()
        play = Playback(skin, fps: library.index.fps, at: now, pose: testing ? nil : play.rest)
        idle.arrive(play.rest, at: now, pace: options.pace, changedLook: true)
        beginStep(at: now)
        delayAmbient()
        if hidden { show(true) }
    }
    private var walkOffset: CGPoint {
        CGPoint(x: play.travel.x * size / cellSize, y: -play.travel.y * size / cellSize)
    }
    private func resetWalk(at t: TimeInterval) {
        guard play.travel != .zero || play.clip.air != nil || play.clip.path != nil || play.clip.light != nil else { return }
        walkLimits = closestScreen(to: panel.frame.center)?.visibleFrame ?? panel.frame
        walkAnchor = panel.frame.origin
        if play.retiring { interruptedMove = nil; return }
        let progress = play.walkProgress(at: t)
        if !flying, let p=play.clip.path?[play.frame(at:t)] {
            walkAnchor.x -= CGFloat(p[0]) * size / cellSize
            walkAnchor.y += CGFloat(p[1]) * size / cellSize
        }
        walkAnchor.x -= walkOffset.x * progress
        walkAnchor.y -= walkOffset.y * progress
    }
    // Leave room for the light plate even when the user has placed the
    // character right on a screen edge. The seat always keeps its anchor.
    private func showPoint(_ i:Int) -> CGPoint {
        let isLeft=play.step.key=="fire-left"
        let space=min(size*0.5,max(0,walkLimits.width-size))
        var targetX=isLeft ? max(walkAnchor.x,walkLimits.minX+space)
                           : min(walkAnchor.x,walkLimits.maxX-size-space)
        let margin=max(0,min(size*0.15,(walkLimits.height-size)*0.5))
        var targetY=min(max(walkAnchor.y,walkLimits.minY+margin),walkLimits.maxY-size-margin)
        if let perch, play.clip.from == "ledge" {
            targetY = walkAnchor.y
            if case let .window(frame, _) = perch.edge {
                let support = size * 0.21 + 7
                targetX = min(max(targetX, frame.minX + support - size/2), frame.maxX - support - size/2)
            }
        }
        let edge=max(0,min(26,min(i,play.clip.frames-1-i)))
        let v=0.5-0.5*cos(.pi*Double(edge)/26)
        return CGPoint(x:round(walkAnchor.x+(targetX-walkAnchor.x)*v),
                       y:round(walkAnchor.y+(targetY-walkAnchor.y)*v))
    }
    private func moveAlongPath(_ t: TimeInterval) {
        if let interruptedMove, pointer?.moved != true {
            let u = min(1, max(0, (t-play.started)/play.duration))
            let f = u*u*(3-2*u)
            let a = interruptedMove.from, b = interruptedMove.to
            let p = CGPoint(x: round(a.x+(b.x-a.x)*f), y: round(a.y+(b.y-a.y)*f))
            if panel.frame.origin != p { panel.setFrameOrigin(p) }
            return
        }
        if play.retiring { return }
        if play.clip.light != nil && pointer?.moved != true {
            let point=showPoint(play.frame(at:t))
            if panel.frame.origin != point {panel.setFrameOrigin(point)}
            return
        }
        guard pointer?.moved != true, flying || play.clip.path != nil else {return}
        var r=panel.frame
        if flying {
            r.origin = play.clip.landing(play.frame(at:t),from:walkAnchor,in:walkLimits,side:size)
        } else if let p=play.clip.path?[play.frame(at:t)] {
            r.origin.x=round(walkAnchor.x + CGFloat(p[0])*size/cellSize)
            r.origin.y=round(walkAnchor.y - CGFloat(p[1])*size/cellSize)
            if landing && play.step.key == "parachute" {
                let progress = min(1,max(0,Double(play.frame(at:t)-42)/98))
                r.origin.y = round(r.origin.y-(walkAnchor.y-walkLimits.minY)*progress)
            }
        }
        let pos=r.within(walkLimits)
        if pos != panel.frame.origin {panel.setFrameOrigin(pos)}
    }
    private func moveWalk(to progress: Double) {
        guard play.travel != .zero, pointer?.moved != true, !play.retiring else { return }
        var r = panel.frame
        r.origin.x = round(walkAnchor.x + walkOffset.x * progress)
        r.origin.y = round(walkAnchor.y + walkOffset.y * progress)
        let new = r.within(walkLimits)
        if new != panel.frame.origin { panel.setFrameOrigin(new) }
    }
    private func clearLights() {
        guard trail.parent != nil else {return}
        panel.removeChildWindow(trail)
        trail.orderOut(nil)
        lights.lines=[]
    }
    private func paintLights(_ i:Int) {
        guard !concealed, !play.retiring, i>=0, let fx=play.clip.light, fx.indices.contains(i), !fx[i].isEmpty else {clearLights();return}
        let r=showPoint(min(i,play.clip.frames-27))
        let bounds=CGRect(x:r.x-size/2,y:r.y-size*24/160,width:size*2,height:size*208/160)
        if trail.frame != bounds {trail.setFrame(bounds,display:false)}
        lights.lines=fx[i]
        lights.needsDisplay=true
        if trail.parent == nil {panel.addChildWindow(trail,ordered:.above);trail.orderFrontRegardless()}
    }
    private func render(at t: TimeInterval) {
        let idx = play.frame(at: t)
        if idx != currentCell {
            sprite.mirroredCel = flying && idx>=17 && idx<play.clip.frames-17 &&
                (play.retiring ? sprite.mirroredCel : walkAnchor.x+size*0.5>walkLimits.midX)
            updateShelf(idx)
            paintLights(idx)
            if !sheet.sameCel(idx, as: currentCell) { sprite.cel = sheet.frame(idx) }
            if play.spinning && options.chimesOn && !testing && !concealed && chimes.count == 3 {
                for (i, mark) in [7, 19, 29].enumerated() where currentCell < mark && idx >= mark && idx - mark < 6 {
                    chimes[i].play()
                }
            }
            currentCell = idx
        }
    }
    @objc private func refresh() {
        let t = now
        followWindow(at: CACurrentMediaTime())
        let cursor = NSEvent.mouseLocation
        if !testing { watchCursor(cursor, at: t) }
        if !manualPause && !concealed && visit == nil && glance == nil {
            while true {
                moveAlongPath(t)
                if play.travel != .zero { moveWalk(to: play.walkProgress(at: t)) }
                let rotating = play.changing
                let target = play.spinning ? play.costume?.target : nil
                guard play.advance(at: t) else { break }
                if let target = target { name = target; reactions = Reactions() }
                if play.atRest {
                    play.started = t
                    idle.arrive(play.rest, at: t, pace: options.pace, changedLook: rotating)
                    savePosition()
                }
                beginStep(at: t)
            }
            render(at: t)
            if let requested = invited, play.atRest {
                invited = nil
                startVisit(at: t, requested: requested)
            } else if options.automatic && options.visitorsEnabled && t >= visits.due && controls == nil && play.atRest {
                startVisit(at: t)
            }
            if visit == nil {
                ambient(at: t)
                renderBubbles(at: t)
            }
        }
        if let visit { renderVisit(visit, at: t) }
        if pointer == nil {
            let p = localPoint(cursor)
            let tx=Int(floor(p.x))
            let through = testing || options.passThrough || currentCell < 0 || !sheet.hits(currentCell, x: sprite.mirroredCel ? library.index.size-1-tx : tx, y: Int(floor(p.y)))
            if panel.ignoresMouseEvents != through { panel.ignoresMouseEvents = through }
        }
    }

    private func localPoint(_ global: CGPoint) -> CGPoint {
        let rect = panel.frame
        return CGPoint(x: (global.x - rect.minX) * cellSize / rect.width,
                       y: (rect.maxY - global.y) * cellSize / rect.height)
    }
    fileprivate func press(_ event: NSEvent) {
        guard !play.changing else { return }
        touched()
        endVisit()
        // A press during the still pose must not drop her hands before
        // the click counter can distinguish a cheek tap from a double tap.
        if play.clip.smileLink == nil || event.modifierFlags.contains(.shift) { stopAmbient() }
        touchFrame = currentCell
        touchKey = play.step.key
        if event.modifierFlags.contains(.shift), let id = library.index.nextLook(after:name) {
            switchSkin(id)
            return
        }
        delayAmbient()
        clickTimer?.invalidate()
        clickTimer = nil
        let p = NSEvent.mouseLocation
        pointer = Press(point: p, origin: panel.frame.origin, local: localPoint(p))
    }
    fileprivate func drag() {
        guard var track = pointer else { return }
        let p = NSEvent.mouseLocation
        let dx = p.x - track.point.x, dy = p.y - track.point.y
        if !track.moved {
            guard hypot(dx, dy) > 3 else { return }
            stopAmbient()
            stopMotion()
            track.restore = perch.map { play.skin.freePose($0.restore) } ?? (play.rest == "ledge" ? play.skin.home : nil)
            clearPerch()
            track.moved = true
            pointer = track
            cancelClicks()
            if !manualPause, play.atRest, play.skin.clips["lift"]?.from == play.step.key {
                perform("lift")
            }
        }
        panel.setFrameOrigin(CGPoint(x: track.origin.x + dx, y: track.origin.y + dy))
    }
    fileprivate func release(_ event: NSEvent) {
        guard let track = pointer else { return }
        touched()
        pointer = nil
        if track.moved {
            finishDrag(at: NSEvent.mouseLocation, restore: track.restore)
            return
        }
        if CACurrentMediaTime() - track.down >= 0.55, !play.skin.choices(.food, at: play.rest).isEmpty {
            cancelClicks()
            quick(.food, pose: play.rest)
            return
        }
        touch = track.local
        taps += 1
        let click = Timer(timeInterval: min(0.29, NSEvent.doubleClickInterval), target: self,
                          selector: #selector(clickComplete), userInfo: nil, repeats: false)
        RunLoop.main.add(click, forMode: .common)
        clickTimer = click
    }
    private func cancelClicks() {
        clickTimer?.invalidate()
        clickTimer = nil
        taps = 0
    }

    private func updateShelf(_ frame: Int, step: Step? = nil) {
        let c = step.flatMap { play.skin.clips[$0.key] } ?? play.clip
        var width = 0
        if (perch == nil || perch?.edge == .shelf) && pointer?.moved != true {
            if c.kind == .transition && (c.to == "ledge" || c.from == "ledge") {
                // Playback.frame already maps the reverse transition.
                let toward = c.to == "ledge" ? frame : c.frames-1-frame
                width = min(53, max(0, (toward*53/max(1,c.frames)-15)*3))
            } else if c.from == "ledge" && c.to == "ledge" {
                width = flying || c.path != nil ? max(0, 53-5*min(frame,c.frames-1-frame)) : 53
            }
        }
        sprite.shelfWidth = width
    }
    private func clearPerch() {
        perch = nil
        sprite.shelfWidth = 0
    }
    private func settle(_ pose: String) {
        let t = now
        let prior = play.step.key
        play.request(pose, at: t, displayed: currentCell)
        afterRequest(from: prior, at: t)
        updateShelf(currentCell)
    }
    private func unseat() {
        guard let current = perch else { return }
        endVisit()
        clearPerch()
        stopAmbient()
        if !play.changing { settle(play.skin.freePose(current.restore)) }
    }
    private func renewPerch() {
        guard let current = perch, let area = closestScreen(to: panel.frame.center)?.visibleFrame else { return }
        guard let p = current.edge.position(panel.frame, in: area) else { unseat(); return }
        panel.setFrameOrigin(p)
    }
    // Only the chosen window is consulted after a drop. Moving a host
    // between displays or resizing it keeps the same relative seat.
    private func followWindow(at t: TimeInterval, lookup: ((CGWindowID) -> WindowEdge?)? = nil) {
        if testing && lookup == nil { return }
        guard var current = perch, case let .window(old, number) = current.edge,
              t >= nextWindowCheck, pointer == nil, !hidden, !play.changing,
              !play.dragging, !flying, play.clip.path == nil else { return }
        nextWindowCheck = t + 0.8
        let live: WindowEdge?
        if let lookup = lookup { live = lookup(number) }
        else if let screen = homeScreen { live = WindowEdge.live(number, primaryTop: screen.frame.maxY) }
        else { live = nil }
        guard let live = live, live.number == number, live.layer == 0 else {
            endVisit(finished: true)
            if !manualPause && options.perchEnabled && play.skin.clips["parachute"] != nil {
                clearPerch()
                // A vanished support takes priority over any queued
                // gesture. Open the canopy now, from this exact anchor.
                invited = nil
                stopGlance()
                play = Playback(play.skin, fps: library.index.fps, at: now, pose: "ledge")
                currentCell = -1
                landing = true
                perform("parachute", returningTo: play.skin.freePose(current.restore))
            } else { unseat() }
            return
        }
        if old == live.frame { return }
        let edge = SeatEdge.window(live.frame, number)
        let center = CGPoint(x: live.frame.minX + current.fraction*live.frame.width, y: live.frame.maxY)
        let desired = CGRect(x: (center.x-size/2).rounded(), y:center.y-size/4, width:size,height:size)
        guard let area = closestScreen(to: center)?.visibleFrame, area.contains(center),
              let p = edge.position(desired, in: area) else { unseat(); return }
        current.edge = edge
        perch = current
        panel.setFrameOrigin(p)
        if play.clip.light != nil { walkAnchor = p; walkLimits = area; paintLights(currentCell) }
    }
    private func finishDrag(at point: CGPoint, restore: String?, simulated: [WindowEdge]? = nil) {
        delayAmbient()
        if play.dragging || play.next.first?.key == "lift" {
            play.dragging = false
            settle(play.rest)
        }
        idle.reschedule(now, options.pace)
        if options.perchEnabled, play.skin.canPerch, !play.changing,
           let area = closestScreen(to: point)?.visibleFrame,
           let edge = SeatEdge.pick(pet: panel.frame, at: point, in: area, windows: {
               if let simulated = simulated { return simulated }
               guard let main = homeScreen else { return [] }
               return WindowEdge.below(panel.windowNumber, primaryTop: main.frame.maxY)
           }), let p = edge.position(panel.frame, in: area) {
            let original = restore ?? play.rest
            let previous = play.skin.freePose(original)
            perch = Perch(edge: edge, restore: previous, centerX: p.x+size/2)
            nextWindowCheck = CACurrentMediaTime() + 0.8
            panel.setFrameOrigin(p)
            settle("ledge")
            resetWalk(at: now)
        } else {
            bringOnscreen(near: point)
            resetWalk(at: now)
            if let original = restore { settle(play.skin.freePose(original)) }
            else if !manualPause, play.atRest, play.skin.clips["bounce"]?.from == play.step.key {
                perform("bounce")
            }
        }
        refresh()
        savePosition()
    }
    private func response(_ count: Int, at p: CGPoint) -> String {
        let pose = play.rest
        if let key = play.skin.contact(count:count, point:p, pose:pose) { return key }
        return reactions.pick(.body, skin: play.skin, pose: pose) ?? pose
    }
    @objc private func clickComplete() {
        if taps == 1, touchKey == play.step.key, (49...118).contains(touch.x),
           (32...111).contains(touch.y), play.smile(at: now, cell: touchFrame) {
            cancelClicks()
            if manualPause { manualPause = false; adjustClock() }
            reactions.last = play.step.key
            delayAmbient()
            beginStep(at: now)
            return
        }
        let id = response(taps, at: touch)
        cancelClicks()
        perform(id, returningTo: play.rest)
    }

    @objc private func statusPressed() {
        if let event = NSApp.currentEvent,
           event.type == .rightMouseUp || event.modifierFlags.contains(.control) {
            toggleControls()
        } else { recover() }
    }
    private var panelState: PanelSnapshot {
        PanelSnapshot(look: name, pose: play.rest, changingTo: play.costume?.target,
                      paused: manualPause, hidden: hidden, fullscreen: fullscreen, flying: flying,
                      size: Int(size.rounded()), options: options)
    }
    fileprivate func toggleControls() {
        touched()
        endVisit()
        cancelClicks()
        if let controls { controls.close(); return }
        guard let screen = closestScreen(to: panel.frame.center) else { return }
        let window = ActionPanel(library: library, state: panelState, near: panel.frame,
                                 area: screen.visibleFrame) { [weak self] in self?.handle($0) }
        controls = window
        window.onClose = { [weak self] in self?.controls = nil }
        window.present(testing: testing)
    }
    private func updateControls() {
        controls?.model.update(panelState)
    }
    private func saveOptions() {
        if !testing { options.save(.standard) }
        savePosition()
        updateControls()
    }
    private func changeOption(_ key: WritableKeyPath<PetOptions,Bool>) {
        var settings = options
        settings[keyPath: key].toggle()
        apply(settings)
    }
    private func apply(_ next: PetOptions) {
        let old = options
        endVisit()
        options = next
        if (old.automatic != next.automatic || old.visitorsEnabled != next.visitorsEnabled ||
            old.passThrough != next.passThrough) && next.automatic && next.visitorsEnabled && !next.passThrough {
            visits.due = now + .random(in: 300...600)
        }
        if old.automatic != next.automatic || old.autoPose != next.autoPose || old.pace != next.pace {
            if !next.automatic { stopAmbient() }
            idle.reschedule(now, next.pace)
        }
        if !next.perchEnabled && old.perchEnabled { unseat() }
        if old.chimesOn != next.chimesOn && !testing {
            if next.chimesOn { chimes.last?.play() }
            else { chimes.forEach { $0.stop() } }
        }
        if old.alwaysOnTop != next.alwaysOnTop {
            panel.level = next.alwaysOnTop ? .floating : .normal
            trail.level = panel.level
            controls?.level = panel.level
        }
        if old.hideFullscreen != next.hideFullscreen { monitorFullscreen(); syncVisibility() }
        if old.passThrough != next.passThrough { refresh() }
        saveOptions()
    }
    private func handle(_ command: PanelCommand) {
        touched()
        cancelClicks()
        switch command {
        case .options(let prefs): apply(prefs)
        case .play(let id): perform(id)
        case .look(let id): switchSkin(id)
        case .visit(let id): startVisit(at: now, requested: id)
        case .size(let side):
            guard Self.sizes.contains(side) else { return }
            resize(CGFloat(side))
            savePosition()
        case .pause: manualPause.toggle(); adjustClock()
        case .hide: show(hidden)
        case .recover: recover()
        case .land:
            if flying && !play.changing { perform(play.rest) }
        case .quit: if !testing { NSApp.terminate(nil) }
        }
        updateControls()
    }

    private func heartIcon() -> NSImage {
        let rows = [
            "              #  ",
            "             ### ",
            "   ###   ###  #  ",
            "  ##### #####    ",
            "  ### #######    ",
            "  ##  #######    ",
            "  ###########    ",
            "   #########     ",
            "    #######      ",
            "  #  #####       ",
            " ###  ###        ",
            "  #    #         "
        ]
        let image = NSImage(size: NSSize(width: 18, height: 16), flipped: true) { _ in
            NSColor.black.setFill()
            for (y, row) in rows.enumerated() {
                for (x, c) in row.enumerated() where c == "#" {
                    NSRect(x: x, y: y + 2, width: 1, height: 1).fill()
                }
            }
            return true
        }
        image.isTemplate = true
        return image
    }
    fileprivate func makeMenu() -> NSMenu {
        let m = NSMenu()
        m.delegate = self
        menuNeedsUpdate(m)
        return m
    }
    private func poseTitle(_ key: String) -> String {
        if key == "stand" { return "站好" }
        return play.skin.clips[key]?.label ?? key
    }
    private func icon(for command: String) -> NSImage? {
        let fields = command.components(separatedBy: "/")
        guard fields.count == 2, ["skin", "play", "motion"].contains(fields[0]) else { return nil }
        let target = fields[0] == "skin" ? fields[1] : name
        guard let skin = library.index.skins[target] else { return nil }
        let id = fields[0] == "skin" ? skin.home : fields[1]
        let path = "cels/\(target)/\(id).png"
        if let image = menuCels[path] { return image }
        let file = library.directory.deletingLastPathComponent().appendingPathComponent(path)
        guard let image = NSImage(contentsOf: file) else { return nil }
        let n = skin.clips[id]?.kind == .pose ? 28 : 22
        image.size = NSSize(width: n, height: n)
        menuCels[path] = image
        return image
    }
    func menuWillOpen(_ menu: NSMenu) {
        touched()
        endVisit()
        cancelClicks()
        menuVisible = true
    }
    func menuDidClose(_ menu: NSMenu) {
        menuVisible = false
        delayAmbient()
    }

    func menuNeedsUpdate(_ menu: NSMenu) {
        menu.autoenablesItems = false
        menu.removeAllItems()
        func add(_ m: NSMenu, _ title: String, _ command: String? = nil, checked: Bool = false,
                 shortcut: String = "", symbol: String? = nil) {
            let row = NSMenuItem(title: title, action: command == nil ? nil : #selector(choose(_:)), keyEquivalent: shortcut)
            row.target = self
            row.representedObject = command
            row.isEnabled = command != nil
            row.state = checked ? .on : .off
            if let symbol = symbol { row.image = NSImage(systemSymbolName: symbol, accessibilityDescription: nil) }
            else if let command = command { row.image = icon(for: command) }
            m.addItem(row)
        }
        func submenu(_ parent: NSMenu, _ title: String, checked: Bool = false, iconKey: String? = nil) -> NSMenu {
            let child = NSMenu(title: title)
            child.autoenablesItems = false
            let header = NSMenuItem(title: title, action: nil, keyEquivalent: "")
            header.state = checked ? .on : .off
            if let iconKey = iconKey { header.image = icon(for: "play/" + iconKey) }
            header.submenu = child
            parent.addItem(header)
            return child
        }
        func randomRow(_ m: NSMenu, pose: String) {
            let picks = play.skin.choices(.fresh, at: pose)
            guard !picks.isEmpty else { return }
            let hasNew = picks.contains { play.skin.clips[$0]?.fresh == true }
            add(m, hasNew ? "随机趣味动作" : "随机动作", "fresh/" + pose, symbol: "shuffle")
        }
        func action(_ m: NSMenu, _ id: String) {
            let clip = play.skin.clips[id]!
            add(m, clip.label + (clip.fresh == true ? "  ✦" : ""), "play/" + id, checked: play.step.key == id)
        }
        let pose = play.rest
        let state = hidden ? "藏起来了" : manualPause ? "已暂停" : play.clip.label
        if let change = play.costume {
            add(menu, "切换中  ·  \(change.skin.label)")
            menu.addItem(.separator())
            add(menu, manualPause ? "继续播放" : "暂停动作", "pause")
            add(menu, hidden ? "显示桌宠" : "暂时隐藏", "hide")
            add(menu, "回到主屏", "home")
            add(menu, "退出桌宠", "quit", shortcut: "q")
            return
        }
        add(menu, "\(play.skin.label)  ·  \(state)")
        if flying {
            add(menu,"结束巡游，回到起点","land")
        } else if let tour = play.skin.tourLabel {
            add(menu,tour,"motion/ride")
        }
        randomRow(menu, pose: pose)
        if !play.skin.choices(.food, at: pose).isEmpty {
            add(menu, "喂点心", "food/" + pose, symbol: "cup.and.saucer")
        }
        if !play.skin.choices(.play, at: pose).isEmpty {
            add(menu, "玩一会", "playtime/" + pose, symbol: "sparkles")
        }
        let walkTitle = play.skin.clips["turn"] != nil ? "走动与转身" : "走动方向"
        let shortcuts = [play.skin.spotlight(at:pose), ActionSection(name:walkTitle, ids:play.skin.directions)]
        for section in shortcuts where !section.ids.isEmpty {
            for start in stride(from: 0, to: section.ids.count, by: 14) {
                let batch = section.ids[start..<min(start+14, section.ids.count)]
                let suffix = section.ids.count > 14 ? " \(1 + start / 14)" : ""
                let group = submenu(menu, section.name + suffix, iconKey: batch.first)
                for id in batch {
                    guard let clip = play.skin.clips[id] else { continue }
                    let seat = section.name == "专属互动" && clip.from == "ledge" ? "  ·  卡片坐" : ""
                    add(group, clip.label + seat, "motion/" + id, checked: play.step.key == id)
                }
            }
        }
        menu.addItem(.separator())
        for key in play.skin.poses {
            let title = poseTitle(key)
            let all = play.skin.actions(at: key)
            let count = all.filter { play.skin.clips[$0]?.fresh == true }.count
            let suffix = count > 0 ? "   ✦ \(count)" : ""
            let poses = submenu(menu, title + suffix, checked: key == pose, iconKey: key)
            add(poses, key == "stand" ? "保持站姿" : "保持" + title, "play/" + key, checked: key == pose)
            randomRow(poses, pose: key)
            guard !all.isEmpty else { continue }
            poses.addItem(.separator())
            let groups = play.skin.sections(at: key)
            if all.count <= 11 {
                let ids = groups.flatMap { $0.ids }
                for fresh in [true, false] {
                    for id in ids where (play.skin.clips[id]?.fresh == true) == fresh { action(poses, id) }
                }
            } else {
                for group in groups {
                    guard let first = group.ids.first else { continue }
                    if group.ids.count == 1 { action(poses, first); continue }
                    let m = submenu(poses, "\(group.name)  ·  \(group.ids.count)", iconKey: first)
                    for id in group.ids { action(m, id) }
                }
            }
        }
        menu.addItem(.separator())
        let skins = submenu(menu, "角色与造型", iconKey:play.skin.home)
        if library.index.skins["clove"] != nil { add(skins, "金克丝") }
        for key in library.index.looks {
            if key == "clove" { skins.addItem(.separator()) }
            add(skins, library.index.skins[key]!.label, "skin/" + key, checked: key == name)
        }
        let settings = submenu(menu, "桌宠设置")
        add(settings, "换装音效", "chimes", checked: options.chimesOn)
        add(settings, "空闲时做小动作", "auto", checked: options.automatic)
        add(settings, "靠边松手坐下", "perch", checked: options.perchEnabled)
        add(settings, "鼠标穿透", "pass", checked: options.passThrough)
        settings.addItem(.separator())
        add(settings, "桌宠大小")
        for s in Self.sizes {
            add(settings, "\(s) × \(s)", "size/\(s)", checked: Int(size.rounded()) == s)
        }
        add(menu, manualPause ? "继续播放" : "暂停动作", "pause")
        add(menu, hidden ? "显示桌宠" : "暂时隐藏", "hide")
        add(menu, "回到主屏", "home")
        menu.addItem(.separator())
        let help = submenu(menu, "怎么玩")
        add(help, "✦ 是趣味动作，每种姿势都可以试试")
        add(help, "点头顶摸摸，点身体换动作")
        add(help, play.skin.choices(.food, at:pose).isEmpty ? "拖动换位置" : "长按喂点心，拖动换位置")
        if play.skin.canPerch { add(help, "拖到窗口上沿或屏幕底部松手，拖离时起身") }
        if let left = play.skin.sideReaction(left:true, at:pose), let right = play.skin.sideReaction(left:false, at:pose),
           let a = play.skin.clips[left], let b = play.skin.clips[right] {
            let target = play.skin.handTargets ? "手" : "侧"
            add(help, "点左" + target + " · " + a.label + "　点右" + target + " · " + b.label)
        }
        if play.skin.actions(at:pose).contains(where:{ play.skin.clips[$0]?.smileLink != nil }) {
            add(help, "托腮时点脸颊，会眯眼微笑")
        }
        add(help, "双击送心，连点三下鼓脸")
        if let next = library.index.nextLook(after:name), let target = library.index.skins[next] {
            add(help, "按住 Shift 单击，切换到" + target.label)
        }
        add(help, "右键或点菜单栏爱心打开菜单")
        add(menu, "退出桌宠", "quit", shortcut: "q")
    }
    @objc private func choose(_ item: NSMenuItem) {
        guard let value = item.representedObject as? String else { return }
        touched()
        cancelClicks()
        let command = value.components(separatedBy: "/")
        switch command[0] {
        case "skin": switchSkin(command[1])
        case "play": perform(command[1], returningTo: play.skin.clips[command[1]]?.air != nil ? play.rest : nil)
        case "motion": perform(command[1], returningTo: play.rest)
        case "fresh": quick(.fresh, pose: command[1])
        case "food": quick(.food, pose: command[1])
        case "playtime": quick(.play, pose: command[1])
        case "size": resize(CGFloat(Int(command[1]) ?? 160)); savePosition()
        case "pause": handle(.pause)
        case "chimes": changeOption(\.chimesOn)
        case "auto": changeOption(\.automatic)
        case "perch": changeOption(\.perchEnabled)
        case "pass": changeOption(\.passThrough)
        case "hide": handle(.hide)
        case "home": handle(.recover)
        case "land": handle(.land)
        case "quit": handle(.quit)
        default: break
        }
        updateControls()
    }

    // Render the actual view and a single original cel into identical
    // RGBA targets. Even a fully opaque double exposure alters the bytes.
    private func compareOriginalPixels() -> Bool {
        let n = library.index.size
        func target() -> CGContext? {
            CGContext(data: nil, width: n, height: n, bitsPerComponent: 8, bytesPerRow: n*4,
                      space: CGColorSpaceCreateDeviceRGB(), bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
        }
        guard let view = target(), let expected = target(),
              let a = view.data, let b = expected.data else { return false }
        let bounds = sprite.bounds
        view.scaleBy(x: CGFloat(n)/bounds.width, y: CGFloat(n)/bounds.height)
        NSGraphicsContext.saveGraphicsState()
        NSGraphicsContext.current = NSGraphicsContext(cgContext: view, flipped: false)
        sprite.draw(bounds)
        NSGraphicsContext.restoreGraphicsState()
        let rect = CGRect(x: 0, y: 0, width: n, height: n)
        expected.interpolationQuality = .none
        expected.setShouldAntialias(false)
        if sprite.shelf { PetShelf(look: name).draw(in: rect, width: sprite.shelfWidth, context: expected) }
        if sprite.mirroredCel { expected.translateBy(x: rect.width, y: 0); expected.scaleBy(x: -1, y: 1) }
        expected.draw(sheet.frame(currentCell), in: rect)
        return memcmp(a, b, n*n*4) == 0
    }

    private func compareDisplayedAlpha(mosaic: CGContext? = nil, tile: Int = 0) -> Bool {
        guard compareOriginalPixels() else { return false }
        let n = library.index.size
        guard let snapshot = sprite.bitmapImageRepForCachingDisplay(in: sprite.bounds),
              let ctx = CGContext(data: nil, width: n, height: n, bitsPerComponent: 8, bytesPerRow: n * 4,
                                  space: CGColorSpaceCreateDeviceRGB(),
                                  bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue | CGBitmapInfo.byteOrder32Big.rawValue)
        else { return false }
        sprite.cacheDisplay(in: sprite.bounds, to: snapshot)
        guard let cg = snapshot.cgImage, let data = ctx.data else { return false }
        ctx.interpolationQuality = .none
        ctx.draw(cg, in: CGRect(x: 0, y: 0, width: n, height: n))
        if let board = mosaic {
            let x = tile % 6 * n, y = board.height - (1 + tile / 6) * n
            board.draw(cg, in: CGRect(x: x, y: y, width: n, height: n))
        }
        let px = data.assumingMemoryBound(to: UInt8.self)
        for y in 0..<n {
            for x in 0..<n {
                let hit = sheet.hits(currentCell, x: sprite.mirroredCel ? n-1-x : x, y: y)
                // The cosmetic shelf is deliberately transparent to mouse events.
                if sprite.shelf && !hit && (117...130).contains(y) && abs(x-80) <= sprite.shelfWidth { continue }
                if hit != (px[(y * n + x) * 4 + 3] >= 128) { return false }
            }
        }
        return true
    }
    private func checkPerches() {
        func verify(_ value: Bool, _ title: String) {
            guard value else { fputs("UI check failed: " + title + "\n", stderr); exit(1) }
        }
        let display = CGRect(x: -1600,y: 980,width: 1500,height: 880)
        let box = WindowEdge.appKit(CGRect(x: -1500,y: -540,width: 880,height: 410), primaryTop: 900)
        verify(box.maxY == 1440 && box.minX == -1500, "secondary display origin")
        let candidate = WindowEdge(frame: box, layer: 0)
        let mock = CGRect(x: -1210,y: 1405,width: 160,height: 160)
        func find(_ rect: CGRect, _ windows: [WindowEdge]) -> SeatEdge? {
            SeatEdge.pick(pet: rect, at: rect.center, in: display, windows: { windows })
        }
        verify(find(mock, []) == nil, "no window data")
        verify(find(mock, [candidate]) == .window(box), "window edge")
        verify(find(mock, [WindowEdge(frame: box, layer: 3)]) == nil, "ignore nonstandard layers")
        let dialog = WindowEdge(frame: CGRect(x:-1160,y:1425,width:62,height:72),layer:0)
        verify(find(mock, [dialog,candidate]) == nil && find(mock, [candidate,dialog]) == .window(box),
               "occluded seat and front-to-back order")
        let high = box.offsetBy(dx: 0,dy: 392)
        verify(find(mock.offsetBy(dx: 0,dy: 392), [WindowEdge(frame: high,layer:0)]) == nil, "head clearance")
        verify(find(mock.offsetBy(dx: -350,dy:0), [candidate]) == nil, "window corner")
        verify(find(mock.offsetBy(dx: 0,dy:110), [candidate]) == nil, "outside drop range")
        for side: CGFloat in [80,120,160,200,240,320] {
            let r = CGRect(x: mock.minX,y: box.maxY-side/4,width: side,height: side)
            let position = find(r,[candidate])?.position(r,in:display)
            verify(position == r.origin, "seat row 120")
            let bottom = CGRect(x:r.minX,y:display.minY-12,width:side,height:side)
            verify(find(bottom,[]) == .shelf && SeatEdge.shelf.position(bottom,in:display)?.y == display.minY, "safe boot room")
        }
        let previous = options.perchEnabled
        options.perchEnabled = true
        guard let area=homeScreen?.visibleFrame, min(area.width,area.height) >= 450 else {
            options.perchEnabled=previous; return
        }
        func finish() {
            for _ in 0..<12 where !play.atRest {
                play.started = now - play.duration - 0.001
                refresh()
            }
        }
        for id in library.index.skins.keys.sorted() {
            resetSkin(id)
            let home = play.skin.home
            let top = area.midY.rounded(), x = (area.midX-80).rounded()
            let win = CGRect(x:x-100,y:top-160,width:360,height:160)
            let mark = WindowEdge(frame:win,layer:0,number:42)
            panel.setFrameOrigin(CGPoint(x:x,y:top-34))
            let hasSeat = play.skin.canPerch
            if hasSeat && play.skin.clips["lift"] != nil {
                perform("lift"); play.dragging = true
                play.started = now - play.duration * 0.52
            }
            finishDrag(at:panel.frame.center,restore:nil,simulated:[mark])
            if hasSeat {
                verify(!play.dragging && play.rest=="ledge" && perch?.edge == .window(win,42), "drop to ledge")
                verify(play.step.key == "on-edge" || play.next.contains(Step(key:"on-edge")), "use sitting transition")
                finish()
                verify(play.step.key=="ledge" && !sprite.shelf && panel.frame.maxY - size*0.75 == top,"seat alignment")
                idle.actionAt=0; ambient(at:now)
                verify(play.playingAmbient && play.clip.from=="ledge" && play.clip.to=="ledge" && play.rest=="ledge", "only card stories when perched")
                let check = nextWindowCheck
                let moved = WindowEdge(frame: win.offsetBy(dx: 31,dy: 26),layer:0,number:42)
                followWindow(at:check) { $0 == 42 ? moved : nil }
                verify(panel.frame.minX == x+31 && panel.frame.minY == top+26-40,"follow moving host")
                followWindow(at:check+0.1) { _ in nil }
                verify(perch != nil, "window query throttle")
                perform("card-wink",returningTo:"ledge")
                verify(!play.playingAmbient && play.step.key=="card-wink" && play.next == [Step(key:"ledge")],"manual priority")
                finish()
                let prior = perch?.restore
                clearPerch()
                panel.setFrameOrigin(CGPoint(x:x,y:top))
                finishDrag(at:panel.frame.center,restore:prior,simulated:[])
                verify(play.step == Step(key:"on-edge", reversed:true), "reverse on detach")
                finish()
                followWindow(at:check+1) { _ in moved }
                verify(panel.frame.minX == x && panel.frame.minY == top, "no pull after drag away")
                panel.setFrameOrigin(CGPoint(x:x,y:top-40))
                finishDrag(at:panel.frame.center,restore:nil,simulated:[mark])
                finish()
                idle.actionAt=0; ambient(at:now)
                followWindow(at:nextWindowCheck) { _ in
                    if id == "classic" { return nil }
                    return WindowEdge(frame:win.offsetBy(dx:0,dy:area.maxY-top-20),layer:0,number:42)
                }
                verify(perch==nil && !play.playingAmbient && play.rest==home,"host closed or too high")
                if id == "classic" {
                    verify(landing && play.step.key == "parachute", "parachute after window closed")
                }
                finish()
                if id == "classic" {
                    verify(!landing && panel.frame.minY == area.minY, "parachute descent to visible bottom")
                }
            }
            verify(play.rest==home && perch==nil && !sprite.shelf, "free drag restores previous pose")
            panel.setFrameOrigin(CGPoint(x:x,y:area.minY-8))
            finishDrag(at:panel.frame.center,restore:nil,simulated:[])
            finish()
            verify(sprite.shelf==hasSeat && (perch != nil)==hasSeat && panel.frame.minY==area.minY, "bottom platform by skin")
            if hasSeat {
                resize(200)
                verify(panel.frame.minY==area.minY && sprite.shelf,"platform resize")
                resize(160)
                unseat(); finish()
            }
            options.perchEnabled=false
            panel.setFrameOrigin(CGPoint(x:x,y:top-40))
            finishDrag(at:panel.frame.center,restore:nil,simulated:[mark])
            verify(perch==nil && play.rest==home, "edge opt out")
            options.perchEnabled=true
        }
        options.perchEnabled = previous
        resetSkin(library.index.looks[0])
        resetPosition()
        print("UI OK  ledge, shelf, occlusion, follow, detach, host close, interruption and opt out")
    }
    private func checkCycle() {
        let ids = library.index.looks
        guard ids.count > 1 else { return }
        func verify(_ ok: Bool, _ label: String) {
            if !ok { fputs("UI check failed: \(label)\n",stderr); exit(1) }
        }
        let previous = options.perchEnabled
        options.perchEnabled = true
        defer { options.perchEnabled = previous; resetSkin(ids[0]); resetPosition() }
        resetSkin(ids[0])
        for next in Array(ids.dropFirst()) + [ids[0]] {
            let shouldAttach = play.skin.canPerch && library.index.skins[next]!.canPerch
            if shouldAttach && perch == nil, let area = homeScreen?.visibleFrame {
                panel.setFrameOrigin(CGPoint(x:round(area.midX-80),y:area.minY))
                finishDrag(at:panel.frame.center,restore:nil,simulated:[])
                for _ in 0..<8 where !play.atRest {
                    play.started = now - play.duration - 0.001; refresh()
                }
            }
            let base = panel.frame.origin
            guard let event = NSEvent.mouseEvent(with:.leftMouseDown, location:.zero,
                      modifierFlags:[.shift], timestamp:now, windowNumber:panel.windowNumber,
                      context:nil, eventNumber:1, clickCount:1, pressure:1) else { exit(1) }
            press(event)
            var swaps = 0
            for _ in 0..<12 where play.changing {
                if play.spinning { swaps += 1 }
                play.started = now - play.duration - 0.001; refresh()
            }
            verify(swaps == 1 && name == next && !play.changing && panel.frame.origin == base, "Shift -> " + next)
            if shouldAttach { verify(perch?.edge == .shelf && sprite.shelf && play.rest == "ledge", "seat after " + next) }
            else { verify(perch == nil, "free after " + next) }
            let saved = positionData().flatMap(Self.decodePosition)
            verify(saved?.look == next && saved?.pose == play.skin.home && saved?.x == base.x && saved?.y == base.y &&
                   saved?.side == 160 && saved?.automatic == options.automatic,"safe position after " + next)
        }
        print("UI OK  Shift cycle and position recovery through \(ids.count) appearances")
    }
    private func checkUI() {
        func require(_ yes: Bool, _ message: String) {
            guard yes else { fputs("UI check failed: \(message)\n", stderr); exit(1) }
        }
        let length = library.index.size
        checkPerches()
        checkCycle()
        checkActivityAndPanel()
        checkVisits()
        checkSwitching()
        require(chimes.count == 3 && chimes.allSatisfy { $0.duration > 0.29 && $0.duration < 0.55 }, "costume chimes")
        let rows = library.index.skins.values.reduce(0) { $0 + ($1.clips.count + 5) / 6 } + ((library.index.swaps?.count ?? 0) + 5) / 6
        var gallery: CGContext?
        var tile = 0
        let previewPath = CommandLine.arguments.dropFirst(2).first
        if previewPath != nil {
            gallery = CGContext(data: nil, width: length * 6, height: rows * length,
                                bitsPerComponent: 8, bytesPerRow: 0, space: CGColorSpaceCreateDeviceRGB(),
                                bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
            gallery?.interpolationQuality = .none
            gallery?.setFillColor(CGColor(red: 0.94, green: 0.94, blue: 0.98, alpha: 1))
            gallery?.fill(CGRect(x: 0, y: 0, width: length * 6, height: rows * length))
        }
        for skin in library.index.looks {
            resetSkin(skin)
            refresh()
            let menu = makeMenu()
            require(menu.numberOfItems >= 10 && sprite.cel != nil, "menu or initial frame")
            var buttons = [String]()
            func visit(_ m: NSMenu, root: Bool = false) {
                if !root { require(m.numberOfItems <= 16, "menu group too long") }
                for row in m.items {
                    if let name = row.representedObject as? String {
                        buttons.append(name)
                        if ["play/","skin/","motion/"].contains(where:{ name.hasPrefix($0) }) {
                            require(row.image != nil, "thumbnail " + name)
                        }
                    }
                    if let child = row.submenu { visit(child) }
                }
            }
            visit(menu, root: true)
            require(buttons.filter { $0.hasPrefix("skin/") } == library.index.looks.map { "skin/" + $0 }, "appearance order")
            require(buttons.contains("chimes") && buttons.contains("perch"), "sound and edge toggles")
            for (id, clip) in play.skin.clips where clip.kind != .transition {
                require(buttons.filter { $0 == "play/" + id }.count == 1, "menu command " + id)
                if play.skin.directions.contains(id) || clip.group == "专属互动" || clip.air != nil {
                    require(buttons.contains("motion/" + id), "motion command " + id)
                }
            }
            for key in play.skin.poses {
                require(buttons.contains("fresh/" + key), "per-pose shuffle " + key)
                play = Playback(play.skin, fps: library.index.fps, at: now, pose: key)
                if play.skin.clips["pet-" + key] != nil {
                    require(response(1, at: CGPoint(x: 80, y: 65)) == "pet-" + key, "seated pat")
                }
                if play.skin.seated { require(play.skin.directions.isEmpty, "no walking in seated skin") }
                beginStep(at:play.started)
                for left in [true,false] {
                    let x = play.skin.handTargets ? (left ? 57 : 103) : (left ? 34 : 126)
                    let id = response(1, at: CGPoint(x: x, y: 118))
                    require(id == play.skin.sideReaction(left:left, at:key), "side reaction " + key)
                    if play.skin.seated || key == "ledge" { require(play.skin.clips[id]?.from == key, "pose specific reaction") }
                    var reachable = 0
                    for y in 80..<length {
                        for x in (left ? (0..<80) : (80..<length)) where sheet.hits(0,x:x,y:y) {
                            if play.skin.contact(count:1,point:CGPoint(x:x,y:y),pose:key) == id { reachable += 1 }
                        }
                    }
                    require(reachable >= 64, "unreachable touch target " + skin + "/" + key + "/" + id)
                }
                let reply = response(1, at: CGPoint(x: 80, y: 125))
                require(play.skin.clips[reply]?.from == key, "seated reaction")
                options.automatic = false
                idle.actionAt = 0
                ambient(at: now)
                require(play.step.key == key, "ambient opt out")
                options.automatic = true
            }
            resetSkin(skin)
            require(compareDisplayedAlpha(), "transparent hit map orientation")
            require(menuCels["cels/\(skin)/\(play.skin.home).png"] != nil, "menu thumbnail")
            for key in play.skin.clips.keys.sorted() {
                autoreleasepool {
                    play = Playback(play.skin, fps: library.index.fps, at: 0)
                    play.request(key, at: 0)
                    while play.step.key != key && play.advance(at: 100_000) {}
                    require(play.step.key == key, "reachable clip \(key)")
                    let thumb = play.clip.thumb ?? 0
                    beginStep(at: play.started + (Double(thumb) + 0.25) / play.fps)
                    require(currentCell == (play.take?[thumb] ?? thumb), "clock \(key)")
                    require(compareDisplayedAlpha(mosaic: gallery, tile: tile), "render \(skin)/\(key)")
                    tile += 1
                }
            }
            tile = (tile + 5) / 6 * 6
            resetSkin(skin)
            if play.skin.clips["lift"] != nil {
                play.request("lift", at: 0)
                play.dragging = true
                require(!play.advance(at: 6), "drag hold")
                let held = play.frame(at: 6)
                play.dragging = false
                play.request(play.rest, at: 6, displayed: held)
                require(play.take?.first == held && play.advance(at: 6+play.duration+0.01) &&
                        play.step.key == play.skin.home, "drag release")
                resetSkin(skin)
            }
            for n in [80, 120, 160, 200, 240, 320, 160] {
                resize(CGFloat(n))
                require(size == CGFloat(n), "window size")
                let p = localPoint(panel.frame.center)
                require(abs(p.x - cellSize / 2) < 0.01 && abs(p.y - cellSize / 2) < 0.01, "coordinates")
            }
            for (n, key) in [(1, "pet"), (2, "heart"), (3, "pout")] where play.skin.clips[key] != nil {
                require(response(n, at: CGPoint(x: 80, y: 55)) == key, "click \(n)")
            }
            for (id, clip) in play.skin.clips where clip.path != nil || clip.air != nil {
                resetSkin(skin)
                let center = homeScreen!.visibleFrame.center
                panel.setFrameOrigin(CGPoint(x: round(center.x-80),y: round(center.y-80)))
                let origin = panel.frame.origin
                play = Playback(play.skin, fps: library.index.fps, at: now, pose: clip.from)
                perform(id)
                for j in [clip.frames/3,clip.frames/2,clip.frames-1] {
                    play.started = now - (Double(j)+0.2)/play.fps
                    refresh()
                    let p=clip.path?[j] ?? [0,0]
                    let expected=clip.air != nil ? clip.landing(currentCell,from:origin,in:walkLimits,side:size) : CGPoint(x:origin.x+CGFloat(p[0]),y:origin.y-CGFloat(p[1]))
                    require(abs(panel.frame.minX-expected.x)<=1 && abs(panel.frame.minY-expected.y)<=1,"flight path "+id)
                    let saved = positionData().flatMap(Self.decodePosition)
                    require(saved?.x == origin.x && saved?.y == origin.y && saved?.look == skin,"flight restore anchor "+id)
                    if clip.air != nil && j==clip.frames-1 {require(panel.frame.origin==origin,"tour landing")}
                }
                resetSkin(skin)
            }
            for (key,clip) in play.skin.clips {
                guard let rows=clip.light,let at=rows.firstIndex(where: {!$0.isEmpty}) else {continue}
                let screen=homeScreen!.visibleFrame
                let start=CGPoint(x:key=="fire-left" ? screen.minX : screen.maxX-size, y:screen.minY)
                panel.setFrameOrigin(start)
                play=Playback(play.skin,fps:library.index.fps,at:0,pose:clip.from)
                play.request(key,at:0)
                beginStep(at:(Double(at)+0.1)/play.fps)
                require(trail.parent === panel && trail.ignoresMouseEvents && lights.lines==rows[at],"outboard layer "+key)
                for f in rows.indices where !rows[f].isEmpty {
                    let base=showPoint(min(f,clip.frames-27))
                    for packed in rows[f] {
                        let x=base.x+CGFloat((packed&511)-80)*size/160
                        let y=base.y+size-CGFloat(((packed >> 9)&255)-24)*size/160
                        let end=x+CGFloat((packed>>17)&31)*size/160
                        require(x>=screen.minX-1 && end<=screen.maxX+1 && y<=screen.maxY+1 && y>=screen.minY-1,"edge plate "+key)
                    }
                }
                let tick=(Double(at)+0.1)/play.fps
                moveAlongPath(tick)
                require(abs(panel.frame.minX-start.x)>=size*0.48,"edge space "+key)
                moveAlongPath(play.duration-0.001)
                render(at:play.duration-0.001)
                require(panel.frame.origin==start && trail.parent == nil,"clear layer "+key)
            }
            resetSkin(skin)
            let routes = ["walk-left", "walk-right", "profile-left", "profile-right", "approach", "depart", "away", "turn"]
            for k in routes where play.skin.clips[k] != nil {
                if let screen = homeScreen, screen.visibleFrame.width > 500 {
                    let c = screen.visibleFrame.center
                    panel.setFrameOrigin(NSPoint(x: round(c.x - size / 2), y: round(c.y - size / 2)))
                    let origin = panel.frame.origin
                    perform(k)
                    let offset = walkOffset, clip = play.clip
                    if let first = clip.moveStart, first >= 2 {
                        play.started = now - Double(first - 1) / play.fps
                        refresh()
                        require(panel.frame.origin == origin, "movement anticipation " + k)
                    }
                    if let first = clip.moveStart, let last = clip.moveEnd {
                        let f = (first + last) / 2
                        play.started = now - (Double(f) + 0.2) / play.fps
                        refresh()
                        let p = clip.fraction(f)
                        require(abs(panel.frame.minX - origin.x - offset.x * p) < 1.1 &&
                                abs(panel.frame.minY - origin.y - offset.y * p) < 1.1, "movement midpoint " + k)
                    }
                    play.started = now - play.duration - 0.01
                    refresh()
                    let bounds = screen.visibleFrame
                    let expected = NSRect(x: origin.x + offset.x, y: origin.y + offset.y,
                                          width: size, height: size).within(bounds)
                    require(abs(panel.frame.minX - expected.x) < 1 && abs(panel.frame.minY - expected.y) < 1,
                            "movement end " + k)
                    if offset != .zero {
                        panel.setFrameOrigin(NSPoint(x: offset.x < 0 ? bounds.minX : bounds.maxX - size,
                                                     y: offset.y < 0 ? bounds.minY : bounds.maxY - size))
                        perform(k)
                        play.started = now - play.duration - 0.01
                        refresh()
                        require(bounds.insetBy(dx: -1, dy: -1).contains(panel.frame), "edge clamp " + k)
                    }
                }
            }
            manualPause = true
            adjustClock()
            let paused = now
            require(paused == now, "pause")
            manualPause = false
            adjustClock()
            show(false)
            require(!panel.isVisible && timer == nil, "hide")
            recover()
            require(panel.isVisible && timer != nil, "restore")
            print("UI OK  \(skin)  \(menu.numberOfItems) menu entries, \(play.skin.clips.count) AppKit renders")
        }
        for (_, effect) in (library.index.swaps ?? [:]).sorted(by: { $0.key < $1.key }) {
            let source=effect.source!
            let destination = effect.target!
            resetSkin(source)
            let keep = play.skin.poses.contains("cross") ? "cross" : play.skin.home
            play = Playback(play.skin, fps: library.index.fps, at: now, pose: keep)
            beginStep(at: now)
            switchSkin(destination)
            var spins = 0, steps = 0
            while play.changing && steps < 16 {
                steps += 1
                let oldStep = play.step, oldPlan = play.next
                perform("heart")
                switchSkin(source)
                require(play.step == oldStep && play.next == oldPlan, "ignored clicks")
                if play.spinning {
                    spins += 1
                    play.started = now - (Double(play.clip.thumb ?? 0) + 0.2) / play.fps
                    refresh()
                    require(compareDisplayedAlpha(mosaic: gallery, tile: tile), "swap render " + source)
                    tile += 1
                }
                play.started = now - play.duration - 0.001
                refresh()
            }
            let target = library.index.skins[destination]!
            require(spins == 1 && !play.changing && name == destination &&
                    play.step.key == (target.poses.contains(keep) ? keep : target.home), "wardrobe return")
            print("UI OK  \(source) → \(destination)  \(steps) steps, landed at \(play.step.key)")
        }
        if let file = previewPath, let cg = gallery?.makeImage() {
            let url = URL(fileURLWithPath: file)
            if let sink = CGImageDestinationCreateWithURL(url as CFURL, "public.png" as CFString, 1, nil) {
                CGImageDestinationAddImage(sink, cg, nil)
                require(CGImageDestinationFinalize(sink), "preview PNG")
            }
        }
        NSApp.terminate(nil)
    }
}

// Exercise the real AppKit clock, panel model and playback queue without
// touching the user's defaults or posting system-wide input events.
private extension Pet {
    func checkActivityAndPanel() {
        func verify(_ result: Bool, _ message: String) {
            if !result { fputs("UI check failed: " + message + "\n", stderr); exit(1) }
        }
        func finish() {
            for _ in 0..<12 where !play.atRest {
                play.started = now - play.duration - 0.001
                refresh()
            }
            verify(play.atRest && play.next.isEmpty && !play.playingAmbient, "unfinished sequence")
        }
        for look in library.index.looks {
            options = PetOptions()
            resetSkin(look)
            idle.poseAt = 0
            refresh()
            finish()
            let seat = play.step.key
            verify(seat != play.skin.home && seat != "stand", "automatic seat " + look)
            if seat == "ledge" { verify(sprite.shelf, "free ledge platform " + look) }
            let deadline = idle.poseAt
            idle.actionAt = 0
            refresh()
            if play.retiring {
                verify(play.playingAmbient && play.step.key == seat, "seated pose release")
                play.started = now-play.duration-0.001
                refresh()
            }
            verify(play.playingAmbient && play.clip.from == seat && play.clip.kind == .action, "seated idle " + look)
            idle.poseAt = 0
            refresh()
            verify(play.clip.kind == .action && play.playingAmbient, "posture interrupted gesture")
            idle.poseAt = deadline
            finish()
            verify(play.step.key == seat && idle.poseAt == deadline, "activity reset posture clock")
            idle.poseAt = 0
            refresh()
            finish()
            verify(play.skin.seated ? play.step.key != seat : play.step.key == "stand", "posture cycle " + look)
            let held = play.step.key
            options.autoPose = false
            options.muted = Set(Category.allCases)
            idle.poseAt = 0
            idle.actionAt = 0
            refresh()
            verify(play.step.key == held && !play.playingAmbient, "disabled category or locked pose")
        }
        options = PetOptions()
        resetSkin("elf")
        guard let rightClick = NSEvent.mouseEvent(with: .rightMouseDown, location: panel.frame.center,
                    modifierFlags: [], timestamp: now, windowNumber: panel.windowNumber,
                    context: nil, eventNumber: 1, clickCount: 1, pressure: 1) else {
            verify(false, "right click event"); return
        }
        sprite.rightMouseDown(with: rightClick)
        guard let window = controls, window.isVisible else { verify(false, "open controls"); return }
        let model = window.model
        verify(!ActionPanel.shouldClose(pinned: false, lostFocus: false, choosing: false, elapsed: 11.999)
               && ActionPanel.shouldClose(pinned: false, lostFocus: false, choosing: false, elapsed: 12)
               && ActionPanel.shouldClose(pinned: false, lostFocus: true, choosing: false, elapsed: 0)
               && !ActionPanel.shouldClose(pinned: true, lostFocus: true, choosing: false, elapsed: 20)
               && !ActionPanel.shouldClose(pinned: false, lostFocus: true, choosing: true, elapsed: 20), "panel dismissal")
        model.select(.wardrobe)
        verify(model.library.index.looks.count == 8 && model.skin.poses.count == 5, "wardrobe")
        model.select(.gallery)
        model.filter.query = "晃脚丫"
        verify(model.visible.map(\.id) == ["card-kick"], "search")
        model.star("elf/card-kick")
        model.select(.favorites)
        verify(model.visible.map(\.id) == ["card-kick"], "favorites")
        model.playRandom()
        verify(play.step.key == "on-edge" && play.next.first?.key == "card-kick", "play from filtered cards")
        finish()
        verify(sprite.shelf && play.step.key == "ledge", "card did not stay seated")
        model.choose(.look("clove"))
        finish()
        verify(model.state.look == "clove" && model.visible.isEmpty, "cross-look favorite")
        model.select(.gallery)
        verify(model.visible.count == play.skin.clips.values.filter { $0.kind == .action }.count, "stale cards")
        model.filter.pose = "knees"
        model.setPose()
        finish()
        verify(play.step.key == "knees", "posture filter")
        model.select(.life)
        model.change { $0.pace = .lively; $0.autoPose = false; $0.autoLook = true }
        verify(options.pace == .lively && !options.autoPose && options.autoLook, "life settings")
        model.select(.settings)
        model.choose(.pause)
        verify(manualPause && model.state.paused, "panel pause")
        model.choose(.pause)
        model.choose(.hide)
        verify(!panel.isVisible && model.state.hidden, "panel hide")
        model.choose(.recover)
        verify(panel.isVisible && !model.state.hidden && !options.passThrough, "panel recovery")
        sprite.rightMouseDown(with: rightClick)
        verify(controls == nil && !window.isVisible, "second right click")
        options = PetOptions()
        resetSkin(library.index.looks[0])
        print("UI OK  independent deadlines, seated activity, action panel, search, favorites, settings and playback")
    }
}

private extension Pet {
    func touched() {
        invited = nil
        moments.touched(at: now)
        stopGlance()
    }

    func stopGlance() {
        moments.suspendLook()
        pendingGlance = nil
        guard glance != nil else { return }
        let t = now
        play.started = t
        beginStep(at: t)
    }

    func watchCursor(_ cursor: CGPoint, at t: TimeInterval) {
        guard canReceiveFriend, options.automatic, !options.muted.contains(.mood), controls == nil,
              visit == nil, !play.playingAmbient else { stopGlance(); return }
        if pendingGlance != nil && play.retiring { return }
        guard play.atRest, play.next.isEmpty else { stopGlance(); return }
        if glance == nil {
            guard let left = pendingGlance ?? moments.watch(cursor, near: panel.frame, at: t)?.left else { return }
            if pendingGlance == nil && play.settlePose(at: t, displayed: currentCell) {
                pendingGlance = left
                return
            }
            pendingGlance = nil
            guard let eyes = try? library.glance(name, pose: play.rest) else { return }
            glance = Glance(started: t, left: left)
            sheet = eyes
            currentCell = -1
        }
        guard let glance else { return }
        guard let frame = glance.frame(at: t) else { stopGlance(); return }
        if frame != currentCell {
            sprite.cel = sheet.frame(frame)
            currentCell = frame
        }
    }

    var windowSupport: CGRect? {
        if case let .window(rect, _) = perch?.edge { return rect }
        return nil
    }

    var canReceiveFriend: Bool {
        !manualPause && !hidden && !fullscreen && !options.passThrough && pointer == nil &&
        !menuVisible && clickTimer == nil && !play.changing && !play.dragging
    }

    func startVisit(at t: TimeInterval, requested: String? = nil) {
        guard canReceiveFriend, visit == nil, glance == nil, pendingGlance == nil else { return }
        if let requested {
            guard requested != name, library.index.skins[requested] != nil else { return }
            controls?.close()
            // Wait for the current release and its return path. Resetting
            // Playback here would teleport a moving host or skip a turn.
            if !play.atRest {
                invited = requested
                let prior = play.step.key
                play.request(play.rest, at: t, displayed: currentCell)
                afterRequest(from: prior, at: t)
                return
            }
        } else {
            guard options.automatic, options.visitorsEnabled, t >= visits.due, controls == nil,
                  play.atRest, play.next.isEmpty, !play.playingAmbient else { return }
        }
        if play.settlePose(at: t, displayed: currentCell) {
            invited = requested
            return
        }
        guard let area = closestScreen(to: panel.frame.center)?.visibleFrame,
              let (id, story) = visits.reserve(at: t, host: name, requested: requested,
                                              looks: library.index.looks, stories: book.stories,
                                              onSill: play.rest == "ledge"),
              let guest = library.index.skins[id] else { return }
        let layout = VisitLayout(host: panel.frame, screen: area, support: windowSupport)
        do {
            visit = try VisitScene(story: story, guestID: id, guestSkin: guest, owner: play, at: t, side: layout.side)
            if let visit { renderVisit(visit, at: t) }
        } catch { NSLog("无法播放串门动作 %@", error.localizedDescription) }
    }

    func renderVisit(_ scene: VisitScene, at t: TimeInterval) {
        let elapsed = t - scene.started
        guard elapsed >= 0, elapsed < VisitScene.duration, canReceiveFriend,
              let area = closestScreen(to: panel.frame.center)?.visibleFrame else { endVisit(finished: true); return }
        let layout = VisitLayout(host: panel.frame, screen: area, side: scene.side, support: windowSupport)
        do {
            let (step, frame, next) = try scene.sample(scene.host, look: name, at: elapsed, library: library)
            visitStep = step
            if sheet !== next || currentCell != frame {
                sprite.mirroredCel = false
                updateShelf(frame, step: step)
                sprite.cel = next.frame(frame)
                sheet = next
                currentCell = frame
            }
            let drawings = try scene.drawings(at: elapsed, layout: layout, library: library, book: book)
            visitLayer.show(drawings, in: layout.bounds, on: panel, testing: testing)
        } catch {
            NSLog("无法显示来访角色 %@", error.localizedDescription)
            endVisit()
        }
    }

    func endVisit(finished: Bool = false) {
        guard visit != nil else { return }
        visit = nil
        visitLayer.dismiss()
        let t = now
        idle.reschedule(t, options.pace)
        defer { visitStep = nil }
        if !finished, let visible = visitStep, canReceiveFriend {
            play.leaveVisit(visible, frame: currentCell, at: t)
            if !play.atRest {
                afterRequest(from: visible.key, at: t)
                return
            }
        }
        play.started = t
        beginStep(at: t)
    }

    var canBlowBubbles: Bool {
        !concealed && !manualPause && !fullscreen && !options.passThrough && visit == nil &&
        !play.changing && !play.retiring && pointer == nil && !menuVisible && SoapBubbles.gestures.contains(play.step.key)
    }

    func renderBubbles(at t: TimeInterval) {
        guard canBlowBubbles, let area = closestScreen(to: panel.frame.center)?.visibleFrame else {
            visitLayer.dismiss()
            return
        }
        let layout = VisitLayout(host: panel.frame, screen: area)
        let items = bubbles.drawings(at: (t-play.started)/play.duration, layout: layout, book: book)
        visitLayer.show(items, in: layout.bounds, on: panel, testing: testing)
    }

    func popBubble(_ id: Int) {
        guard canBlowBubbles else { return }
        touched()
        let t = now
        bubbles.pop(id, at: (t-play.started)/play.duration)
        renderBubbles(at: t)
    }
}

private extension Pet {
    func checkVisits() {
        func verify(_ ok: Bool, _ label: String) {
            if !ok { fputs("UI check failed: " + label + "\n", stderr); exit(1) }
        }
        func finishPoseRelease() {
            guard play.retiring && play.clip.kind == .pose else { return }
            play.started = now-play.duration-0.001
            refresh()
        }
        func snapshot(_ view: NSView) -> NSBitmapImageRep {
            view.layoutSubtreeIfNeeded()
            view.displayIfNeeded()
            guard let image = view.bitmapImageRepForCachingDisplay(in: view.bounds) else { exit(1) }
            view.cacheDisplay(in: view.bounds, to: image)
            return image
        }
        func write(_ rep: NSBitmapImageRep, to file: String) {
            do {
                let data = rep.representation(using: .png, properties: [:])
                verify(data != nil, "visit PNG")
                try data?.write(to: URL(fileURLWithPath: file))
            } catch { verify(false, "visit PNG write") }
        }
        guard let area = homeScreen?.visibleFrame else { verify(false, "desktop for visits"); return }
        let origin = CGPoint(x: (area.maxX-190).rounded(), y: (area.midY-80).rounded())
        options = PetOptions()
        resetSkin("classic")
        panel.setFrameOrigin(origin)
        visits = VisitSchedule(at: now)
        visits.due = 0
        options.automatic = false
        refresh()
        verify(visit == nil, "manual mode")
        options.automatic = true
        options.visitorsEnabled = false
        refresh()
        verify(visit == nil, "opt out")
        options.visitorsEnabled = true
        options.passThrough = true
        refresh()
        verify(visit == nil, "click through")
        options.passThrough = false
        menuVisible = true
        refresh()
        verify(visit == nil, "menu open")
        menuVisible = false
        fullscreen = true
        refresh()
        verify(visit == nil, "fullscreen")
        fullscreen = false
        pointer = Press(point: origin, origin: origin, local: .zero)
        refresh()
        verify(visit == nil, "drag")
        pointer = nil
        perform("hello")
        refresh()
        finishPoseRelease()
        verify(visit == nil && play.step.key == "hello", "wait for action")
        resetSkin("classic")
        refresh()
        finishPoseRelease()
        guard let first = visit else { verify(false, "first automatic visit"); return }
        verify(first.guestID == "clove" && first.story.id == "moth" && first.side == -1, "first visitor and side")
        renderVisit(first, at: first.started+4.5)
        verify(visitLayer.items.count == 1, "no duplicate butterfly before handoff")
        renderVisit(first, at: first.started+5.7)
        verify(visitLayer.visible && visitLayer.transparent && visitLayer.items.count >= 2 && compareDisplayedAlpha(),
               "guest, prop and host hit mask")
        handle(.pause)
        verify(visit == nil && !visitLayer.visible && manualPause && panel.frame.origin == origin, "pause cleans visit")
        handle(.pause)
        resetSkin("clove")
        visits = VisitSchedule(at: now)
        visits.due = 0
        play.started = now-0.65
        refresh()
        verify(play.retiring && visit == nil && compareOriginalPixels(), "settle before automatic visit")
        finishPoseRelease()
        verify(visit?.guestID == "classic" && visit?.story.id == "shark", "Clove gets the original")
        handle(.hide)
        verify(visit == nil && !visitLayer.visible && hidden, "hide cleans visit")
        handle(.hide)
        resetSkin("classic")
        toggleControls()
        guard let controls, let view = controls.contentView else { verify(false, "visit controls"); return }
        controls.model.select(.life)
        if let file = CommandLine.arguments.dropFirst(4).first { write(snapshot(view), to: file) }
        controls.model.change { $0.visitorsEnabled = false; $0.automatic = false }
        controls.model.choose(.visit("elf"))
        verify(visit?.guestID == "elf" && visit?.story.id == "snow" && self.controls == nil &&
               !options.visitorsEnabled && !options.automatic, "preview without enabling automatic visits")
        perform("hello")
        verify(visit == nil && !visitLayer.visible && play.step.key == "hello", "manual override")
        options = PetOptions()
        resetSkin("classic")
        let shot = CommandLine.arguments.dropFirst(3).first
        let board = shot == nil ? nil : NSImage(size: NSSize(width: 1440, height: 720))
        board?.lockFocus()
        for (i, story) in book.stories.filter({ $0.motion != .still }).enumerated() {
            let id = story.visitor == "*" ? library.index.looks[1+i%7] : story.visitor
            let owner = id == "classic" ? "clove" : "classic"
            resetSkin(owner)
            let side: CGFloat = i % 2 == 0 ? -1 : 1
            let point = CGPoint(x: side < 0 ? origin.x : area.minX+30, y: origin.y)
            panel.setFrameOrigin(point)
            let base = panel.frame
            do {
                let scene = try VisitScene(story: story, guestID: id, guestSkin: library.index.skins[id]!,
                                           owner: play, at: now, side: side)
                visit = scene
                let highlight = story.id == "moth" ? 5.7 : 4.85
                for t in [0.50,1.50,highlight,8.60,10.10,VisitScene.duration] {
                    renderVisit(scene, at: scene.started+t)
                    if t == VisitScene.duration {
                        verify(visit == nil && !visitLayer.visible && panel.frame == base && play.step.key == play.skin.home,
                               "return after visit " + story.id)
                    } else {
                        verify(name == owner && visitLayer.visible && visitLayer.transparent, "visit layer " + story.id)
                    }
                    if t == highlight, board != nil {
                        let tile = CGRect(x: (i%4)*360, y: (2-i/4)*240, width: 360, height: 240)
                        NSGraphicsContext.saveGraphicsState()
                        tile.clip()
                        NSColor(calibratedWhite: 0.96, alpha: 1).setFill()
                        tile.fill()
                        let center = (base.midX+visitLayer.items[0].rect.midX)/2
                        for surface in [sprite as NSView, visitLayer as NSView] {
                            let rect = surface.window!.frame.offsetBy(dx: tile.midX-center, dy: tile.minY+24-base.minY)
                            snapshot(surface).draw(in: rect, from: .zero, operation: .sourceOver, fraction: 1,
                                                   respectFlipped: false, hints: nil)
                        }
                        NSGraphicsContext.restoreGraphicsState()
                    }
                }
            } catch { verify(false, error.localizedDescription) }
        }
        board?.unlockFocus()
        if let shot, let data = board?.tiffRepresentation, let image = NSBitmapImageRep(data: data) {
            write(image, to: shot)
        }
        let quietShot = CommandLine.arguments.dropFirst(5).first
        let quiet = quietShot == nil ? nil : NSImage(size: NSSize(width: 960, height: 200))
        quiet?.lockFocus()
        if quiet != nil {
            NSColor(calibratedWhite: 0.96, alpha: 1).setFill()
            CGRect(x: 0, y: 0, width: 960, height: 200).fill()
        }
        func capture(_ x: CGFloat) {
            guard quiet != nil else { return }
            snapshot(sprite).draw(in: CGRect(x:x, y:20, width:size, height:size), from:.zero,
                                  operation:.sourceOver, fraction:1, respectFlipped:false, hints:nil)
        }
        resetSkin("classic")
        let t = now
        moments = QuietMoments(at: t)
        let frame = panel.frame
        let far = CGPoint(x: frame.minX-250, y: frame.midY)
        let left = CGPoint(x: frame.minX-20, y: frame.midY)
        let right = CGPoint(x: frame.maxX+20, y: frame.midY)
        watchCursor(left, at: t)
        watchCursor(left, at: t+1)
        verify(glance == nil, "no glance at startup")
        watchCursor(far, at: t+2)
        watchCursor(left, at: t+3)
        watchCursor(left, at: t+3.36)
        watchCursor(left, at: t+4.08)
        verify(glance?.left == true && currentCell == 8 && compareDisplayedAlpha(), "left glance")
        capture(20)
        watchCursor(left, at: t+5)
        verify(glance == nil && panel.frame == frame && play.step.key == "stand" && compareDisplayedAlpha(),
               "glance return")
        watchCursor(far, at: t+30)
        watchCursor(right, at: t+31)
        watchCursor(right, at: t+31.36)
        watchCursor(right, at: t+32.08)
        verify(glance?.left == false && currentCell == 24 && compareDisplayedAlpha(), "right glance")
        capture(200)
        handle(.play("hello"))
        verify(glance == nil && play.step.key == "hello", "glance yields to manual action")
        resetSkin("classic")
        moments = QuietMoments(at: now-181)
        refresh()
        verify(play.playingAmbient && play.rest == "stand" && play.next.contains(Step(key:"nap")),
               "sleep transition from stand")
        for _ in 0..<5 where play.step.key != "nap" {
            play.started = now-play.duration-0.01
            refresh()
        }
        verify(play.step.key == "nap", "arrival at nap")
        play.started = now-play.duration*0.55
        refresh()
        capture(380)
        handle(.play("hello"))
        verify(!play.playingAmbient && moments.napAt > now+179, "manual wake and nap timer")
        resetSkin("classic")
        visits = VisitSchedule(at: now)
        play = Playback(play.skin, fps: library.index.fps, at: now, pose: "ledge")
        beginStep(at: now)
        visits.due = 0
        refresh()
        finishPoseRelease()
        guard let meeting = visit else { verify(false, "automatic sill visit"); return }
        renderVisit(meeting, at: meeting.started+5.63)
        verify(meeting.story.id == "sill" && sprite.shelf && visitLayer.items.first?.shelf != nil &&
               visitLayer.transparent && compareDisplayedAlpha(), "two shelves and shared glance")
        if quiet != nil {
            let center = (panel.frame.midX+visitLayer.items[0].rect.midX)/2
            for surface in [sprite as NSView, visitLayer as NSView] {
                let box = surface.window!.frame.offsetBy(dx: 750-center, dy: 20-panel.frame.minY)
                snapshot(surface).draw(in: box, from: .zero, operation: .sourceOver, fraction: 1,
                                       respectFlipped: false, hints: nil)
            }
        }
        quiet?.unlockFocus()
        if let quietShot, let data = quiet?.tiffRepresentation, let image = NSBitmapImageRep(data:data) {
            write(image, to: quietShot)
        }
        endVisit()
        resetSkin("classic")
        handle(.visit("clove"))
        verify(visit?.story.id == "moth", "sitting does not consume the first butterfly")
        endVisit()
        print("UI OK  glance in both directions, naps, wake, seated guests and first story")
        // A visit must leave a live anchor intact while the supporting
        // window moves, and yield immediately to the parachute on closure.
        resetSkin("classic")
        let support = WindowEdge(frame: CGRect(x: area.midX-180, y: area.midY-140, width: 360, height: 140),
                                 layer: 0, number: 42)
        panel.setFrameOrigin(CGPoint(x: area.midX-80, y: area.midY-40))
        finishDrag(at: panel.frame.center, restore: nil, simulated: [support])
        for _ in 0..<6 where !play.atRest {
            play.started = now-play.duration-0.01
            refresh()
        }
        let anchor = panel.frame
        handle(.visit("clove"))
        if let scene = visit {
            renderVisit(scene, at: scene.started+4.5)
            let seat = visitLayer.items[0]
            verify(scene.story.id == "sill" && seat.shelf == nil &&
                   abs(seat.rect.minY+seat.rect.height/4-support.frame.maxY) <= 1 &&
                   support.frame.minX < seat.rect.midX && seat.rect.midX < support.frame.maxX, "shared window ledge")
            let moved = WindowEdge(frame: support.frame.offsetBy(dx: 10, dy: 20), layer: 0, number: 42)
            followWindow(at: nextWindowCheck) { _ in moved }
            renderVisit(scene, at: scene.started+5.75)
            verify(panel.frame == anchor.offsetBy(dx: 10, dy: 20) &&
                   visitLayer.items[0].rect == seat.rect.offsetBy(dx: 10, dy: 20), "both follow during visit")
            renderVisit(scene, at: scene.started+11)
            verify(play.step.key == "ledge" && perch?.edge == .window(moved.frame,42) &&
                   panel.frame == anchor.offsetBy(dx: 10, dy: 20), "live anchor survived visit")
        } else { verify(false, "window visit") }
        handle(.visit("star"))
        followWindow(at: nextWindowCheck) { _ in nil }
        verify(visit == nil && !visitLayer.visible && landing && play.step.key == "parachute", "close during visit")
        for id in library.index.looks {
            resetSkin(id)
            let gesture = play.skin.clips["bubble"]!
            play = Playback(play.skin, fps: library.index.fps, at: now, pose: gesture.from)
            perform("bubble")
            play.started = now-play.duration*0.60
            refresh()
            let targets = visitLayer.items.filter { $0.bubble != nil }
            verify(targets.count == 3 && visitLayer.hitBubble(at: panel.frame.origin) == nil, "bubble bounds")
            for target in targets {
                guard let key = visitLayer.hitBubble(at: target.rect.center) else { verify(false, "bubble center"); return }
                popBubble(key)
                verify(!visitLayer.items.contains { $0.bubble == key }, "popped once")
            }
            changeOption(\.passThrough)
            verify(!visitLayer.visible && visitLayer.transparent && play.step.key == "bubble", "bubbles pass through")
            changeOption(\.passThrough)
        }
        options = PetOptions()
        visits = VisitSchedule(at: now)
        moments = QuietMoments(at: now)
        resetSkin("classic")
        resetPosition()
        print("UI OK  all 13 visits, previews, blockers, live window, parachute, bubbles and cleanup")
    }
}

private extension Pet {
    func checkSwitching() {
        func verify(_ ok: Bool, _ label: String) {
            guard ok else { fputs("UI switch check failed: " + label + "\n", stderr); exit(1) }
        }
        func finish() {
            for _ in 0..<12 where !play.atRest {
                play.started = now-play.duration-0.001
                refresh()
            }
            verify(play.atRest && play.next.isEmpty, "unfinished queue")
        }
        guard let area = homeScreen?.visibleFrame else { return }
        let origin = CGPoint(x: round(area.midX-80), y: round(area.midY-80))
        options = PetOptions()
        moments = QuietMoments(at: now)
        visits = VisitSchedule(at: now)
        panel.setFrameOrigin(origin)
        for look in library.index.looks {
            resetSkin(look)
            for pose in play.skin.poses where pose != "ledge" {
                play = Playback(play.skin, fps: library.index.fps, at: now, pose: pose)
                beginStep(at: now)
                perform("ledge")
                verify(play.clip.kind == .transition && play.settlingPose == "ledge" && play.next.count == 1,
                       "direct ledge " + pose)
                play.started = now-play.duration*0.49
                refresh()
                let width = sprite.shelfWidth, cell = currentCell
                perform(pose)
                verify(play.step.reversed && play.frame(at: now) == cell && sprite.shelfWidth == width &&
                       width > 0 && width < 53, "reverse ledge " + pose)
                finish()
                verify(play.step.key == pose && !sprite.shelf, "ledge cleanup")
            }
        }
        resetSkin("classic")
        let t = now
        let left = CGPoint(x: panel.frame.minX-10, y: panel.frame.midY)
        play.started = t-0.8
        refresh()
        let standing = currentCell
        watchCursor(.zero, at: t-2)
        watchCursor(left, at: t-1)
        watchCursor(left, at: t)
        verify(pendingGlance == true && play.take?.first == standing && compareOriginalPixels(),
               "finish animated pose before glancing")
        finish()
        watchCursor(left, at: t+1)
        watchCursor(left, at: t+1.7)
        verify(glance?.left == true && compareOriginalPixels(), "original gaze frame")
        handle(.play("hello"))
        verify(glance == nil && play.step.key == "hello" && currentCell == 0 &&
               compareOriginalPixels(), "manual gaze interruption")
        finish()
        // Releasing a held drag should use its suspended drawing and
        // leave the panel where the user dropped it.
        play.started = now-0.5
        refresh()
        pointer = Press(point: panel.frame.center, origin: origin, local: .zero, moved: true)
        perform("lift")
        verify(play.retiring && !play.dragging, "lift queued from animated rest")
        play.started = now-play.duration-0.001
        refresh()
        verify(play.dragging && play.step.key == "lift", "suspended lift")
        play.started = now-5.5
        refresh()
        let suspended = currentCell
        pointer = nil
        finishDrag(at: panel.frame.center, restore: nil, simulated: [])
        verify(play.take?.first == suspended && !play.dragging && compareOriginalPixels(), "lift landing")
        finish()
        verify(panel.frame.origin == origin && play.step.key == "stand", "fixed drop anchor")
        // The current animated stand cell must be visible at the handoff.
        play.started = now-0.8
        refresh()
        let resting = currentCell
        perform("hello")
        verify(play.retiring && play.step.key == "stand" && play.take?.first == resting &&
               compareOriginalPixels(), "animated rest joint")
        play.started = now-play.duration-0.001
        refresh()
        verify(play.step.key == "hello" && compareOriginalPixels(), "animated rest exit")
        play.started = now-play.duration*0.42
        refresh()
        let hand = currentCell
        perform("pizza")
        let deadline = play.started+play.duration
        verify(play.frame(at: play.started) == hand && play.retiring, "hand-off at visible frame")
        perform("gamepad")
        perform("blanket")
        verify(play.started+play.duration == deadline && play.next.map(\.key) == ["knees-down","blanket","knees"],
               "last request replaces older queue")
        finish()
        verify(play.step.key == "knees", "latest gesture")
        play.startAmbient("nap", at: now)
        beginStep(at: now)
        play.started = now-play.duration*0.50
        refresh()
        let sleeping = currentCell
        perform("blanket")
        verify(play.frame(at: play.started) == sleeping && play.next.map(\.key) == ["blanket","knees"] &&
               !play.playingAmbient && compareOriginalPixels(), "wake in place")
        finish()
        perform("blanket")
        play.started = now-play.duration*0.45
        refresh()
        let held = currentCell
        handle(.visit("clove"))
        verify(visit == nil && invited == "clove" && play.frame(at: play.started) == held, "wait for invitation")
        finish()
        guard let scene = visit else { verify(false,"invitation lost"); return }
        renderVisit(scene, at: scene.started+4.4)
        let guestCell = currentCell
        perform("wink")
        verify(visit == nil && !visitLayer.visible && play.step.key == scene.story.host &&
               play.frame(at: play.started) == guestCell && compareOriginalPixels(), "leave visit from displayed pose")
        finish()
        perform("gamepad")
        for _ in 0..<4 where play.clip.kind == .transition {
            play.started = now-play.duration-0.001
            refresh()
        }
        play.started = now-play.duration*0.58
        refresh()
        switchSkin("clove")
        verify(play.retiring && play.next.filter { $0 == .wardrobe }.count == 1 &&
               compareOriginalPixels(), "one planned swap")
        finish()
        verify(name == "clove" && play.step.key == "cross", "restore after interrupted swap")

        // Drag across the middle of the screen while flying or walking.
        // No reflection, fresh playback, or pull back to the launch site.
        resetSkin("classic")
        for id in ["ride", "jump-up", "profile-left"] {
            let clip = play.skin.clips[id]!
            panel.setFrameOrigin(CGPoint(x: origin.x+50, y: origin.y))
            play = Playback(play.skin, fps: library.index.fps, at: now, pose: clip.from)
            beginStep(at: now)
            perform(id)
            play.started = now-play.duration*0.5
            refresh()
            let shown = currentCell, mirror = sprite.mirroredCel
            stopMotion()
            let drop = CGPoint(x: origin.x-50, y: origin.y)
            panel.setFrameOrigin(drop)
            finishDrag(at: panel.frame.center, restore: nil, simulated: [])
            verify(play.take?.first == shown && play.retiring && sprite.mirroredCel == mirror &&
                   compareOriginalPixels(), "drag moving drawing " + id)
            play.started = now-play.duration*0.35
            refresh()
            verify(panel.frame.origin == drop && compareOriginalPixels(), "retain drop point " + id)
            finish()
            verify(panel.frame.origin == drop, "no pull to old anchor " + id)
        }

        // Optional contact sheet: one row per gesture, from the displayed
        // source through the handoff to the first clean resting frame.
        let ids = ["parachute","shoulder","powpow","skyhop","ride","profile-left","gamepad","nap"]
        let path = CommandLine.arguments.dropFirst(6).first
        let board = path == nil ? nil : NSImage(size: NSSize(width: 960, height: 160*ids.count))
        board?.lockFocus()
        func capture(_ row: Int, _ column: Int) {
            verify(compareOriginalPixels(), "atlas pixels \(ids[row]) \(column)")
            guard board != nil, let image = sprite.bitmapImageRepForCachingDisplay(in: sprite.bounds) else { return }
            sprite.cacheDisplay(in: sprite.bounds, to: image)
            let rect = NSRect(x: column*160, y: (ids.count-1-row)*160, width: 160, height: 160)
            NSColor(calibratedWhite: row.isMultiple(of: 2) ? 0.96 : 0.91, alpha: 1).setFill()
            rect.fill()
            image.draw(in: rect, from:.zero, operation:.sourceOver, fraction:1, respectFlipped:false, hints:nil)
        }
        for (i,id) in ids.enumerated() {
            resetSkin("classic")
            panel.setFrameOrigin(origin)
            let clip = play.skin.clips[id]!
            play = Playback(play.skin, fps: library.index.fps, at: now, pose: clip.from)
            beginStep(at: now)
            perform(id)
            play.started = now-play.duration*0.50
            refresh()
            let here = panel.frame.origin, shown = currentCell
            capture(i,0)
            perform(clip.to)
            let start = play.started
            verify(panel.frame.origin == here && play.frame(at: start) == shown && play.retiring,
                   "no movement jump " + id)
            let target = clip.travel(id) == .zero ? origin : here
            for (column,dt) in [0, 1/play.fps, 2/play.fps, play.duration*0.5].enumerated() {
                let t = start + dt
                moveAlongPath(t)
                moveWalk(to: play.walkProgress(at: t))
                render(at:t)
                capture(i,column+1)
                if column == 3 {
                    verify(abs(panel.frame.minX-(target.x+here.x)/2) <= 1 &&
                           abs(panel.frame.minY-(target.y+here.y)/2) <= 1, "midpoint " + id)
                }
            }
            finish()
            verify(panel.frame.origin == target && play.step.key == clip.to,
                   "landing " + id)
            capture(i,5)
        }
        board?.unlockFocus()
        if let path, let data = board?.tiffRepresentation, let rep = NSBitmapImageRep(data: data),
           let png = rep.representation(using: .png, properties: [:]) {
            do { try png.write(to: URL(fileURLWithPath:path)) }
            catch { verify(false, "handoff PNG") }
        }
        options = PetOptions()
        moments = QuietMoments(at: now)
        visits = VisitSchedule(at: now)
        resetSkin("classic")
        resetPosition()
        print("UI OK  exact RGBA cels, reversible ledges, rapid requests, waking, visits, costume, drags and landing")
    }
}
