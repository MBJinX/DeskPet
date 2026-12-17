import AppKit
import SwiftUI
import QuartzCore

struct PanelSnapshot: Equatable {
    var look, pose: String
    var changingTo: String?
    var paused, hidden, fullscreen, flying: Bool
    var size: Int
    var options: PetOptions
}

enum PanelCommand {
    case play(String), look(String), visit(String), size(Int), options(PetOptions)
    case pause, hide, recover, land, quit
}

enum PanelPage: String, CaseIterable {
    case gallery = "全部动作", favorites = "我的收藏", wardrobe = "角色与造型"
    case life = "自主生活", settings = "桌宠设置"
}

@MainActor
final class PanelModel: ObservableObject {
    let library: Library
    private let send: (PanelCommand) -> Void
    private var previews = [String:NSImage]()
    private var catalog: ActionCatalog
    @Published private(set) var state: PanelSnapshot
    @Published var page = PanelPage.gallery
    @Published var filter = ActionFilter() {
        didSet { selection = nil }
    }
    @Published var pinned = false
    @Published var remaining = 12
    @Published var selection: String?

    init(library: Library, state: PanelSnapshot, send: @escaping (PanelCommand) -> Void) {
        self.library = library
        self.state = state
        self.send = send
        catalog = ActionCatalog(skin: library.index.skins[state.look]!, look: state.look)
    }
    var skin: Skin { library.index.skins[state.look]! }
    var options: PetOptions { state.options }
    var visible: [ActionCatalog.Entry] {
        catalog.matching(filter, favorites: page == .favorites ? options.favorites : nil)
    }
    var status: String {
        if state.paused { return "动作已暂停" }
        if let target = state.changingTo { return "换装中 · " + (library.index.skins[target]?.label ?? "") }
        return options.automatic ? "自主生活 · " + options.pace.title : "手动模式"
    }
    func update(_ next: PanelSnapshot) {
        guard state != next else { return }
        if state.look != next.look {
            catalog = ActionCatalog(skin: library.index.skins[next.look]!, look: next.look)
            previews.removeAll()
            filter = ActionFilter()
        }
        state = next
    }
    func thumbnail(_ id: String, look: String? = nil) -> NSImage {
        let key = (look ?? state.look) + "/" + id
        if let image = previews[key] { return image }
        let url = library.directory.deletingLastPathComponent().appendingPathComponent("cels/" + key + ".png")
        guard let image = NSImage(contentsOf: url) else { return NSImage() }
        previews[key] = image
        return image
    }
    func select(_ target: PanelPage) {
        if target != page { filter = ActionFilter(); page = target }
    }
    func choose(_ command: PanelCommand) {
        switch command {
        case .play(let id):
            guard state.changingTo == nil, let clip = skin.clips[id] else { return }
            selection = clip.kind == .pose ? skin.poseName(id) : clip.label + " · " + skin.poseName(clip.from)
        case .look(let id):
            guard state.changingTo == nil, id != state.look else { return }
        default: break
        }
        send(command)
    }
    func change(_ edit: (inout PetOptions) -> Void) {
        var updated = options
        edit(&updated)
        send(.options(updated))
    }
    func star(_ key: String) {
        change { prefs in
            if !prefs.favorites.insert(key).inserted { prefs.favorites.remove(key) }
        }
    }
    func playRandom() {
        if let item = visible.randomElement() { choose(.play(item.id)) }
    }
    func setPose() {
        if filter.pose.isEmpty { select(.wardrobe) }
        else { choose(.play(filter.pose)) }
    }
}

// Keep one modeless panel. Its activity clock runs even if playback is paused.
@MainActor
final class ActionPanel: NSPanel, NSWindowDelegate {
    let model: PanelModel
    var onClose: (() -> Void)?
    private var timer: Timer?
    private var lastActivity = CACurrentMediaTime()
    private var lostFocus = false
    private var menuDepth = 0
    override var canBecomeKey: Bool { true }
    override var canBecomeMain: Bool { true }

    init(library: Library, state: PanelSnapshot, near pet: CGRect, area: CGRect,
         send: @escaping (PanelCommand) -> Void) {
        model = PanelModel(library: library, state: state, send: send)
        let w = min(730, area.width), h = min(680, area.height - 36)
        super.init(contentRect: CGRect(x: 0, y: 0, width: w, height: h),
                   styleMask: [.titled, .closable], backing: .buffered, defer: false)
        title = "DeskPet · 桌宠面板"
        isReleasedWhenClosed = false
        hidesOnDeactivate = false
        isFloatingPanel = true
        level = state.options.alwaysOnTop ? .floating : .normal
        titlebarAppearsTransparent = true
        appearance = NSAppearance(named: .aqua)
        backgroundColor = .white
        collectionBehavior = [.moveToActiveSpace, .fullScreenAuxiliary]
        acceptsMouseMovedEvents = true
        delegate = self
        let host = NSHostingView(rootView: DeskPetControls(model: model))
        host.frame = CGRect(x: 0, y: 0, width: w, height: h)
        contentView = host
        setContentSize(NSSize(width: w, height: h))
        let desiredX = pet.maxX + 16 + w <= area.maxX ? pet.maxX + 16 : pet.minX - 16 - w
        let x = max(area.minX, min(desiredX, area.maxX - frame.width))
        let y = max(area.minY, min(pet.midY - frame.height/2, area.maxY - frame.height))
        setFrameOrigin(CGPoint(x: x.rounded(), y: y.rounded()))
        let center = NotificationCenter.default
        center.addObserver(self, selector: #selector(menuStarted), name: NSMenu.didBeginTrackingNotification, object: nil)
        center.addObserver(self, selector: #selector(menuEnded), name: NSMenu.didEndTrackingNotification, object: nil)
    }
    func present(testing: Bool) {
        lastActivity = CACurrentMediaTime()
        if testing { alphaValue = 0; orderFrontRegardless(); return }
        NSApp.activate(ignoringOtherApps: true)
        makeKeyAndOrderFront(nil)
        let tick = Timer(timeInterval: 0.25, target: self, selector: #selector(poll), userInfo: nil, repeats: true)
        timer = tick
        RunLoop.main.add(tick, forMode: .common)
    }
    @objc private func menuStarted() { menuDepth += 1 }
    @objc private func menuEnded() { menuDepth = max(0, menuDepth - 1); lastActivity = CACurrentMediaTime() }
    func windowDidBecomeKey(_ notification: Notification) { lostFocus = false; lastActivity = CACurrentMediaTime() }
    func windowDidResignKey(_ notification: Notification) { lostFocus = true }
    func windowWillClose(_ notification: Notification) {
        timer?.invalidate()
        timer = nil
        NotificationCenter.default.removeObserver(self)
        onClose?()
    }
    override func sendEvent(_ event: NSEvent) {
        switch event.type {
        case .leftMouseDown, .rightMouseDown, .mouseMoved, .leftMouseDragged, .scrollWheel, .keyDown:
            lastActivity = CACurrentMediaTime()
        default: break
        }
        if event.type == .keyDown && event.keyCode == 53 && menuDepth == 0 { close(); return }
        super.sendEvent(event)
    }
    override func performKeyEquivalent(with event: NSEvent) -> Bool {
        if event.modifierFlags.intersection(.deviceIndependentFlagsMask) == .command,
           let text = firstResponder as? NSTextView {
            switch event.charactersIgnoringModifiers {
            case "a": text.selectAll(nil)
            case "x": text.cut(nil)
            case "c": text.copy(nil)
            case "v": text.paste(nil)
            default: return super.performKeyEquivalent(with: event)
            }
            return true
        }
        return super.performKeyEquivalent(with: event)
    }
    static func shouldClose(pinned: Bool, lostFocus: Bool, choosing: Bool, elapsed: Double) -> Bool {
        !pinned && !choosing && (lostFocus || elapsed >= 12)
    }
    @objc private func poll() {
        let dt = CACurrentMediaTime() - lastActivity
        if Self.shouldClose(pinned: model.pinned, lostFocus: lostFocus, choosing: menuDepth > 0, elapsed: dt) {
            close()
            return
        }
        let n = max(1, 12 - Int(dt))
        if !model.pinned && n != model.remaining { model.remaining = n }
    }
}

private extension Color {
    static let violet = Color(red: 0.373, green: 0.271, blue: 0.785)
    static let lavender = Color(red: 0.933, green: 0.912, blue: 1)
    static let panelBG = Color(red: 0.966, green: 0.964, blue: 0.985)
    static let ink = Color(red: 0.15, green: 0.135, blue: 0.243)
    static let subtle = Color(red: 0.407, green: 0.388, blue: 0.496)
    static let border = Color(red: 0.888, green: 0.88, blue: 0.932)
}

private struct PanelButton: ButtonStyle {
    var primary = false
    var selected = false
    var height: CGFloat = 32
    var danger = false
    @Environment(\.isEnabled) private var enabled
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .font(.system(size: 13, weight: .medium))
            .foregroundColor(primary ? .white : danger ? Color(red: 0.70, green: 0.14, blue: 0.32) :
                                selected ? .violet : .ink)
            .lineLimit(1).padding(.horizontal, 12).frame(height: height)
            .background(primary ? Color.violet : selected ? .lavender : .white)
            .cornerRadius(8)
            .overlay(RoundedRectangle(cornerRadius: 8).stroke(primary || selected ? Color.violet : .border))
            .opacity(!enabled ? 0.45 : configuration.isPressed ? 0.68 : 1)
    }
}

private struct TileStyle: ButtonStyle {
    var selected: Bool
    @State private var hovering = false
    func makeBody(configuration: Configuration) -> some View {
        configuration.label
            .background(selected || configuration.isPressed ? Color.lavender : .white)
            .cornerRadius(12)
            .overlay(RoundedRectangle(cornerRadius: 12)
                .stroke(selected || hovering ? Color.violet : .border, lineWidth: selected ? 1.6 : 1))
            .onHover { hovering = $0 }
    }
}

@MainActor
private struct DeskPetControls: View {
    @ObservedObject var model: PanelModel
    private var state: PanelSnapshot { model.state }
    private var prefs: PetOptions { state.options }
    private var skin: Skin { model.skin }
    private let columns = Array(repeating: GridItem(.flexible(), spacing: 10), count: 4)
    private let halves = [GridItem(.flexible(), alignment: .leading), GridItem(.flexible(), alignment: .leading)]

    var body: some View {
        VStack(spacing: 0) {
            header
            Divider()
            Group {
                switch model.page {
                case .gallery, .favorites: gallery
                case .wardrobe: wardrobe
                case .life: life
                case .settings: settings
                }
            }.frame(maxWidth: .infinity, maxHeight: .infinity)
            Divider()
            footer
        }
        .background(Color.panelBG).foregroundColor(.ink).accentColor(.violet)
        .font(.system(size: 13)).environment(\.colorScheme, .light)
    }
    private func image(_ id: String, look: String? = nil, size: CGFloat = 72) -> some View {
        Image(nsImage: model.thumbnail(id, look: look)).interpolation(.none).resizable()
            .scaledToFit().frame(width: size, height: size).accessibilityHidden(true)
    }
    private var header: some View {
        HStack(spacing: 6) {
            image(skin.home, size: 56)
            VStack(alignment: .leading, spacing: 4) {
                Text(skin.label).font(.system(size: 17, weight: .bold))
                Text(model.status).font(.system(size: 12)).foregroundColor(.subtle)
            }.lineLimit(1).minimumScaleFactor(0.8)
            Spacer(minLength: 6)
            ForEach(PanelPage.allCases, id: \.self) { page in
                let selected = page == model.page
                Button { model.select(page) } label: {
                    Text(page.rawValue).font(.system(size: 14, weight: selected ? .semibold : .medium))
                        .lineLimit(1).minimumScaleFactor(0.85)
                        .padding(.horizontal, 11).frame(height: 34)
                        .foregroundColor(selected ? .violet : .subtle)
                        .background(selected ? Color.lavender : .clear).cornerRadius(9)
                        .contentShape(Rectangle())
                }.buttonStyle(.plain)
            }
        }.padding(.horizontal, 20).frame(height: 72).background(Color.white)
    }

    private var filters: some View {
        HStack(spacing: 10) {
            HStack(spacing: 8) {
                Image(systemName: "magnifyingglass").foregroundColor(.subtle)
                TextField("搜索动作名称", text: $model.filter.query).textFieldStyle(.plain)
                if !model.filter.query.isEmpty {
                    Button { model.filter.query = "" } label: {
                        Image(systemName: "xmark.circle.fill").foregroundColor(.subtle)
                    }.buttonStyle(.plain).accessibilityLabel("清空搜索")
                }
            }.padding(.horizontal, 12).frame(height: 36).background(Color.white).cornerRadius(8)
                .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.border))
            Menu {
                Picker("筛选姿势", selection: $model.filter.pose) {
                    Text("全部姿势").tag("")
                    ForEach(skin.poses, id: \.self) { id in Text(skin.poseName(id)).tag(id) }
                }.pickerStyle(.inline).labelsHidden()
            } label: {
                HStack {
                    Text(model.filter.pose.isEmpty ? "全部姿势" : skin.poseName(model.filter.pose))
                    Spacer()
                    Image(systemName: "chevron.down").font(.system(size: 10))
                }.contentShape(Rectangle())
            }.menuStyle(.borderlessButton).menuIndicator(.hidden).padding(.horizontal, 12)
                .frame(width: 132, height: 36).background(Color.white).cornerRadius(8)
                .overlay(RoundedRectangle(cornerRadius: 8).stroke(Color.border))
            Button(model.filter.pose.isEmpty ? "切换姿势" : "使用姿势") { model.setPose() }
                .buttonStyle(PanelButton(height: 36))
            Button { model.playRandom() } label: {
                Label("随机播放", systemImage: "shuffle")
            }.buttonStyle(PanelButton(primary: true, height: 36))
                .disabled(model.visible.isEmpty || state.changingTo != nil)
        }
    }

    private var categories: some View {
        let values = [("", "全部"), ("fun", "趣味动作")] + Category.allCases.map { ($0.rawValue, $0.title) }
        return HStack(spacing: 6) {
            ForEach(values, id: \.0) { key, title in
                let selected = model.filter.section == key
                Button { model.filter.section = key } label: {
                    Text(title).font(.system(size: 13, weight: selected ? .semibold : .regular))
                        .frame(maxWidth: .infinity).frame(height: 29)
                        .foregroundColor(selected ? .white : .subtle)
                        .background(selected ? Color.violet : .clear)
                        .cornerRadius(8).contentShape(Rectangle())
                }.buttonStyle(.plain)
            }
        }
    }

    private var gallery: some View {
        let cards = model.visible
        let emptyStars = model.page == .favorites && !prefs.favorites.contains { $0.hasPrefix(state.look + "/") }
        return VStack(spacing: 12) {
            filters
            categories
            if cards.isEmpty {
                VStack(spacing: 12) {
                    Image(systemName: emptyStars ? "star" : "magnifyingglass").font(.system(size: 28))
                    Text(emptyStars ? "还没有收藏。在「全部动作」里点卡片上的星标即可收藏。" : "没有匹配的动作，试试重置筛选。")
                }.foregroundColor(.subtle).frame(maxWidth: .infinity, maxHeight: .infinity)
            } else {
                ScrollView {
                    LazyVGrid(columns: columns, spacing: 10) {
                        ForEach(cards) { item in card(item) }
                    }.padding(2)
                }.id(model.filter).id(state.look).id(model.page)
            }
            HStack {
                if let selected = model.selection {
                    Text("已选择  " + selected).foregroundColor(.violet)
                } else {
                    Text("\(cards.count) 个动作   ·   点卡片播放，点星标收藏。需要时会自动换姿势。")
                        .foregroundColor(.subtle)
                }
                Spacer()
                Button("重置筛选") { model.filter = ActionFilter() }.buttonStyle(PanelButton(height: 28))
            }.font(.system(size: 12)).padding(.horizontal, 2)
        }.padding(.horizontal, 20).padding(.top, 16).padding(.bottom, 12)
    }

    private func card(_ item: ActionCatalog.Entry) -> some View {
        let starred = prefs.favorites.contains(item.key)
        let name = item.title + " · " + item.poseName
        return ZStack(alignment: .topTrailing) {
            Button { model.choose(.play(item.id)) } label: {
                VStack(spacing: 2) {
                    image(item.id)
                    Text(item.title).font(.system(size: 13, weight: .semibold))
                        .lineLimit(1).minimumScaleFactor(0.80)
                    Text(item.poseName).font(.system(size: 11)).foregroundColor(.subtle)
                }.padding(.horizontal, 8).frame(maxWidth: .infinity).frame(height: 121).contentShape(Rectangle())
            }.buttonStyle(TileStyle(selected: model.selection == name))
                .disabled(state.changingTo != nil).help(name).accessibilityLabel("播放 " + name)
            Button { model.star(item.key) } label: {
                Image(systemName: starred ? "star.fill" : "star").font(.system(size: 15, weight: .medium))
                    .foregroundColor(starred ? Color.orange : .subtle)
                    .frame(width: 32, height: 32).contentShape(Rectangle())
            }.buttonStyle(.plain).padding(3).help(starred ? "取消收藏" : "加入收藏")
                .accessibilityLabel((starred ? "取消收藏 " : "收藏 ") + name)
        }
    }

    private func tile(_ title: String, id: String, look: String? = nil, selected: Bool,
                      command: PanelCommand) -> some View {
        Button { model.choose(command) } label: {
            VStack(spacing: 5) {
                image(id, look: look, size: 82)
                Text(title).font(.system(size: 13, weight: .semibold)).lineLimit(1).minimumScaleFactor(0.8)
            }.frame(maxWidth: .infinity).frame(height: 122).contentShape(Rectangle())
        }.buttonStyle(TileStyle(selected: selected)).disabled(state.changingTo != nil)
    }
    private var wardrobe: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 12) {
                heading("选择造型")
                LazyVGrid(columns: columns, spacing: 10) {
                    ForEach(model.library.index.looks, id: \.self) { look in
                        let entry = model.library.index.skins[look]!
                        tile(entry.label, id: entry.home, look: look, selected: state.look == look, command: .look(look))
                    }
                }
                heading("选择姿势").padding(.top, 5)
                HStack(spacing: 10) {
                    ForEach(skin.poses, id: \.self) { pose in
                        tile(skin.poseName(pose), id: pose, selected: state.pose == pose, command: .play(pose))
                    }
                }
                hint(prefs.automatic && prefs.autoPose ? "想保持当前姿势，可在「自主生活」里关闭自动切换。" :
                    "点击姿势直接切换，点「全部动作」挑选互动。")
            }.padding(22)
        }
    }

    private func heading(_ text: String) -> some View {
        Text(text).font(.system(size: 16, weight: .semibold))
    }
    private func hint(_ text: String) -> some View {
        Text(text).font(.system(size: 13)).foregroundColor(.subtle)
            .lineSpacing(5).fixedSize(horizontal: false, vertical: true)
    }
    private func box<Content: View>(@ViewBuilder _ content: () -> Content) -> some View {
        VStack(alignment: .leading, spacing: 13, content: content)
            .padding(18).frame(maxWidth: .infinity, alignment: .leading)
            .background(Color.white).cornerRadius(12)
            .overlay(RoundedRectangle(cornerRadius: 12).stroke(Color.border))
    }
    private func flag(_ title: String, _ path: WritableKeyPath<PetOptions,Bool>) -> some View {
        Toggle(title, isOn: Binding(get: { model.options[keyPath: path] }, set: { value in
            model.change { $0[keyPath: path] = value }
        })).toggleStyle(.checkbox)
    }
    private var inviteHelp: String? {
        if state.hidden { return "先显示桌宠，就能邀请朋友了。" }
        if state.paused { return "继续播放后就能邀请朋友了。" }
        if state.changingTo != nil { return "等换装结束再邀请朋友。" }
        if state.fullscreen { return "退出全屏后就能邀请朋友了。" }
        if prefs.passThrough { return "先在桌宠设置中关闭鼠标穿透。" }
        return nil
    }
    private var visits: some View {
        box {
            HStack {
                heading("请朋友来")
                Spacer()
                flag("偶尔有朋友串门", \.visitorsEnabled).disabled(!prefs.automatic)
            }
            HStack(spacing: 8) {
                ForEach(model.library.index.looks.filter { $0 != state.look }, id: \.self) { look in
                    if let friend = model.library.index.skins[look] {
                        Button { model.choose(.visit(look)) } label: {
                            VStack(spacing: 3) {
                                image(friend.home, look: look, size: 54)
                                Text(friend.label).font(.system(size: 12)).lineLimit(1).minimumScaleFactor(0.8)
                            }.frame(maxWidth: .infinity).padding(.vertical, 8)
                        }.buttonStyle(TileStyle(selected: false)).help("邀请" + friend.label + "来串门")
                    }
                }
            }.disabled(inviteHelp != nil).opacity(inviteHelp == nil ? 1 : 0.5)
            hint(inviteHelp ?? (prefs.automatic && prefs.visitorsEnabled
                ? "点头像就能邀请朋友。平时每隔约 20～40 分钟，会有一位朋友来玩十秒。"
                : "自动串门已关闭。点头像仍可邀请朋友一起玩十秒。"))
        }
    }
    private var life: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                box {
                    HStack {
                        flag("自主生活", \.automatic).font(.system(size: 16, weight: .semibold))
                        Spacer()
                        ForEach(Pace.allCases, id: \.self) { pace in
                            Button { model.change { $0.pace = pace } } label: {
                                Text(pace.title).frame(width: 56)
                            }.buttonStyle(PanelButton(selected: prefs.pace == pace)).disabled(!prefs.automatic)
                        }
                    }
                    hint(prefs.automatic ? prefs.pace.timing + "     ·     " +
                        (prefs.autoPose ? prefs.pace.poseTiming : "保持当前姿势") : "已关闭，角色会保持当前姿势。")
                }
                visits
                hint("鼠标在身边停一停，她会偷看一眼，久没理她会打盹。卡片坐时邀请朋友，就能一起晃脚丫。")
                box {
                    heading("自由活动")
                    LazyVGrid(columns: halves, spacing: 15) {
                        flag(skin.seated ? "自动换坐姿" : "自动切换站坐", \.autoPose)
                        flag("偶尔走动", \.roam).disabled(skin.directions.isEmpty)
                        flag("偶尔巡游", \.autoTour).disabled(skin.tourLabel == nil)
                        flag("随机切换造型", \.autoLook)
                    }
                    hint(skin.seated ? "大头方块可以在五种坐姿之间切换。" :
                        "坐在窗口上沿时会留在原处。拖回桌面空处即可恢复自由活动。")
                }.disabled(!prefs.automatic)
                box {
                    heading("允许随机播放的动作")
                    LazyVGrid(columns: halves, spacing: 15) {
                        ForEach(Category.allCases.filter { $0 != .move }, id: \.self) { group in
                            Toggle(group.title, isOn: Binding(get: { !model.options.muted.contains(group) }, set: { value in
                                model.change {
                                    if value { $0.muted.remove(group) } else { $0.muted.insert(group) }
                                }
                            })).toggleStyle(.checkbox)
                        }
                    }
                    hint("只影响空闲时的随机动作。移动探索由上方的走动和巡游开关控制。")
                }.disabled(!prefs.automatic)
                hint("设置会自动保存。关闭自主生活后，仍可点击角色或手动点播。")
            }.padding(20)
        }
    }
    private var settings: some View {
        ScrollView {
            VStack(alignment: .leading, spacing: 14) {
                box {
                    heading("显示大小")
                    HStack {
                        ForEach(Pet.sizes, id: \.self) { size in
                            Button { model.choose(.size(size)) } label: {
                                Text("\(size) px").frame(maxWidth: .infinity)
                            }.buttonStyle(PanelButton(selected: size == state.size))
                        }
                    }
                }
                box {
                    heading("显示与交互")
                    LazyVGrid(columns: halves, spacing: 14) {
                        flag("始终置顶", \.alwaysOnTop)
                        flag("全屏时隐藏", \.hideFullscreen)
                        flag("靠边松手坐下", \.perchEnabled).disabled(!skin.canPerch)
                        flag("换装音效", \.chimesOn)
                        flag("鼠标穿透", \.passThrough)
                        Button("找回桌宠") { model.choose(.recover) }.buttonStyle(PanelButton())
                    }
                    hint("右键菜单栏爱心打开面板。单击爱心可找回桌宠并关闭鼠标穿透。")
                }
                box {
                    heading("操作提示")
                    hint("点头顶摸摸，点身体换动作，双击送心，连点三下鼓脸。\n长按喂点心，按住 Shift 单击换装。按住 Option 右键可打开快捷菜单。\n拖到窗口上沿或桌面底边松手就能坐下。拖回空处可起身。")
                }
            }.padding(20)
        }
    }
    private var footer: some View {
        HStack(spacing: 10) {
            Toggle("固定面板", isOn: $model.pinned).toggleStyle(.checkbox)
            Text(model.pinned ? "按 Esc 关闭" : "无操作 \(model.remaining) 秒后收起")
                .font(.system(size: 12)).foregroundColor(.subtle)
            Spacer()
            if state.flying {
                Button("结束巡游") { model.choose(.land) }.disabled(state.changingTo != nil)
            }
            Button(state.paused ? "继续" : "暂停") { model.choose(.pause) }
            Button(state.hidden ? "显示" : "隐藏") { model.choose(.hide) }
            Button("退出桌宠") { model.choose(.quit) }.buttonStyle(PanelButton(danger: true))
        }.buttonStyle(PanelButton()).padding(.horizontal, 22).frame(height: 56).background(Color.white)
    }
}
