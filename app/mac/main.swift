import AppKit
import ImageIO
import UniformTypeIdentifiers

// Build the Finder icon from the same unscaled first cel the app displays.
func writeIcon(_ library: Library, to folder: URL) throws {
    let skin = library.index.skins[library.index.looks[0]]!
    let frame = try library.open(skin.clips[skin.home]!).frame(0)
    let cutout = frame.cropping(to: CGRect(x: 26, y: 0, width: 108, height: 103)) ?? frame
    let color = CGColorSpace(name: CGColorSpace.sRGB)!
    for n in [16, 32, 128, 256, 512] {
        for scale in [1, 2] {
            let size = n * scale
            guard let ctx = CGContext(data: nil, width: size, height: size,
                                      bitsPerComponent: 8, bytesPerRow: size * 4, space: color,
                                      bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
            else { throw PetError("图标画布初始化失败") }
            let unit = CGFloat(size) / 128
            ctx.scaleBy(x: unit, y: unit)
            let rect = CGRect(x: 11, y: 11, width: 106, height: 106)
            let path = CGPath(roundedRect: rect, cornerWidth: 24, cornerHeight: 24, transform: nil)
            ctx.saveGState()
            ctx.setShadow(offset: CGSize(width: 0, height: -2 * unit), blur: 4 * unit,
                          color: CGColor(red: 0.04, green: 0.05, blue: 0.3, alpha: 0.34))
            ctx.addPath(path)
            ctx.setFillColor(CGColor(red: 0.87, green: 0.99, blue: 1, alpha: 1))
            ctx.fillPath()
            ctx.restoreGState()
            ctx.addPath(path)
            ctx.clip()
            let colors = [CGColor(red: 0.52, green: 0.80, blue: 1.00, alpha: 1),
                          CGColor(red: 0.83, green: 0.99, blue: 0.98, alpha: 1)] as CFArray
            let gradient = CGGradient(colorsSpace: color, colors: colors, locations: [0, 1])!
            ctx.drawLinearGradient(gradient, start: CGPoint(x: 62, y: 11), end: CGPoint(x: 62, y: 117), options: [])
            ctx.interpolationQuality = size >= 128 ? .none : .high
            ctx.draw(cutout, in: CGRect(x: 10, y: 11, width: 108, height: 103))
            ctx.setFillColor(CGColor(red: 1, green: 1, blue: 1, alpha: 0.9))
            for (x, y) in [(101, 97), (29, 34)] {
                ctx.fill(CGRect(x: x - 1, y: y - 5, width: 2, height: 10))
                ctx.fill(CGRect(x: x - 4, y: y - 1, width: 8, height: 2))
            }
            let suffix = scale == 1 ? "" : "@2x"
            let url = folder.appendingPathComponent("icon_\(n)x\(n)\(suffix).png")
            guard let image = ctx.makeImage(),
                  let dest = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)
            else { throw PetError("无法生成图标") }
            CGImageDestinationAddImage(dest, image, nil)
            guard CGImageDestinationFinalize(dest) else { throw PetError("无法写入图标") }
        }
    }
}

// Store one representative cel per command. Opening a menu should never have
// to decode every animation, especially while the character is already playing.
func writeMenuCels(_ library: Library) throws {
    let root = library.directory.deletingLastPathComponent().appendingPathComponent("cels")
    for (name, skin) in library.index.skins {
        let directory = root.appendingPathComponent(name, isDirectory: true)
        try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
        for (key, clip) in skin.clips where clip.kind != .transition {
            try autoreleasepool {
                let marker = min(clip.frames - 1, max(0, clip.thumb ?? 0))
                let image = try library.open(clip).frame(marker)
                let thumbnail = CGContext(data: nil, width: 72, height: 72, bitsPerComponent: 8, bytesPerRow: 0,
                                          space: CGColorSpace(name: CGColorSpace.sRGB)!,
                                          bitmapInfo: CGImageAlphaInfo.premultipliedLast.rawValue)
                thumbnail?.interpolationQuality = .high
                thumbnail?.draw(image, in: CGRect(x: 0, y: 0, width: 72, height: 72))
                let url = directory.appendingPathComponent(key + ".png")
                guard let writer = CGImageDestinationCreateWithURL(url as CFURL, UTType.png.identifier as CFString, 1, nil)
                else { throw PetError("菜单缩略图创建失败") }
                CGImageDestinationAddImage(writer, thumbnail?.makeImage() ?? image, nil)
                guard CGImageDestinationFinalize(writer) else { throw PetError("菜单缩略图写入失败") }
            }
        }
    }
}

@main
struct Entry {
    @MainActor static func main() {
        let args = Array(CommandLine.arguments.dropFirst())
        let mode = args.first ?? ""
        let bundleAtlas = Bundle.main.resourceURL?.appendingPathComponent("atlas", isDirectory: true)
        do {
            guard let atlas = bundleAtlas else { throw PetError("找不到桌宠资源。请重新解压完整的应用。") }
            let library = try Library(atlas)
            switch mode {
            case "--check":
                try audit(library)
            case "--icon" where args.count == 2:
                try writeIcon(library, to: URL(fileURLWithPath: args[1], isDirectory: true))
                try writeMenuCels(library)
            default:
                let app = NSApplication.shared
                app.setActivationPolicy(.accessory)
                let delegate = try Pet(library, testing: mode == "--ui-check")
                app.delegate = delegate
                withExtendedLifetime(delegate) { app.run() }
            }
        } catch {
            if mode.hasPrefix("--") {
                fputs("JinxPet: \(error.localizedDescription)\n", stderr)
            } else {
                let _ = NSApplication.shared
                NSAlert(error: error).runModal()
            }
            exit(1)
        }
    }
}
