import MetalKit
import SwiftUI

/// Created once per reader. Pipelines, indices and the two adjacent printed
/// sheets are prepared before a drag begins, never inside the fragment loop.
@MainActor
final class PaperRenderer {
    let device: MTLDevice
    private let queue: MTLCommandQueue
    private let pipeline: MTLRenderPipelineState
    private let depth: MTLDepthStencilState
    private let indices: MTLBuffer
    private let buffers: [MTLBuffer]
    private var next = 0
    private let free = DispatchSemaphore(value: 3)

    init?() {
        guard let gpu = MTLCreateSystemDefaultDevice(),
              let queue = gpu.makeCommandQueue(),
              let library = gpu.makeDefaultLibrary(),
              let vertex = library.makeFunction(name: "paperVertex"),
              let fragment = library.makeFunction(name: "paperFragment") else { return nil }
        let descriptor = MTLRenderPipelineDescriptor()
        descriptor.vertexFunction = vertex
        descriptor.fragmentFunction = fragment
        descriptor.colorAttachments[0].pixelFormat = .bgra8Unorm_srgb
        descriptor.depthAttachmentPixelFormat = .depth32Float
        let test = MTLDepthStencilDescriptor()
        test.depthCompareFunction = .lessEqual
        test.isDepthWriteEnabled = true
        let capacity = CurlMesh.vertexCount * MemoryLayout<CurlMesh.Vertex>.stride
        let buffers = (0..<3).compactMap { _ in
            gpu.makeBuffer(length: capacity, options: .storageModeShared)
        }
        guard buffers.count == 3,
              let pipeline = try? gpu.makeRenderPipelineState(descriptor: descriptor),
              let depth = gpu.makeDepthStencilState(descriptor: test),
              let indices = CurlMesh.indices.withUnsafeBytes({ bytes in
                  gpu.makeBuffer(bytes: bytes.baseAddress!, length: bytes.count, options: .storageModeShared)
              }) else { return nil }
        self.device = gpu
        self.queue = queue
        self.pipeline = pipeline
        self.depth = depth
        self.indices = indices
        self.buffers = buffers
    }

    private enum TextureError: Error { case allocation, mipmaps }

    func texture(_ image: CGImage) throws -> MTLTexture {
        // ImageRenderer can return opaque, wide-gamut or high-bit-depth images.
        // Normalize every page to one known format before uploading.
        let w = image.width, h = image.height
        let spec = MTLTextureDescriptor.texture2DDescriptor(pixelFormat: .bgra8Unorm_srgb,
                                                             width: w, height: h, mipmapped: true)
        spec.storageMode = .shared
        spec.usage = .shaderRead
        let info = CGBitmapInfo.byteOrder32Little.rawValue | CGImageAlphaInfo.premultipliedFirst.rawValue
        guard let texture = device.makeTexture(descriptor: spec),
              let rgb = CGColorSpace(name: CGColorSpace.sRGB),
              let bitmap = CGContext(data: nil, width: w, height: h, bitsPerComponent: 8,
                                     bytesPerRow: 4 * w, space: rgb, bitmapInfo: info),
              let pixels = bitmap.data else { throw TextureError.allocation }
        bitmap.draw(image, in: CGRect(x: 0, y: 0, width: CGFloat(w), height: CGFloat(h)))
        texture.replace(region: MTLRegionMake2D(0, 0, w, h), mipmapLevel: 0,
                        withBytes: pixels, bytesPerRow: bitmap.bytesPerRow)
        // The renderer submits the first draw on this same ordered queue.
        guard let command = queue.makeCommandBuffer(),
              let blit = command.makeBlitCommandEncoder() else { throw TextureError.mipmaps }
        blit.generateMipmaps(for: texture)
        blit.endEncoding()
        command.commit()
        return texture
    }

    func draw(_ mesh: CurlMesh, front: MTLTexture, back: MTLTexture, in view: MTKView) {
        guard let pass = view.currentRenderPassDescriptor, let drawable = view.currentDrawable,
              let command = queue.makeCommandBuffer(),
              let encoder = command.makeRenderCommandEncoder(descriptor: pass) else { return }
        guard free.wait(timeout: .now()) == .success else {
            encoder.endEncoding()
            view.setNeedsDisplay()
            return
        }
        let buffer = buffers[next]
        next = (next + 1) % buffers.count
        mesh.vertices.withUnsafeBytes { bytes in
            buffer.contents().copyMemory(from: bytes.baseAddress!, byteCount: bytes.count)
        }
        encoder.setRenderPipelineState(pipeline)
        encoder.setDepthStencilState(depth)
        encoder.setCullMode(.none)
        encoder.setVertexBuffer(buffer, offset: 0, index: 0)
        encoder.setFragmentTexture(front, index: 0)
        encoder.setFragmentTexture(back, index: 1)
        encoder.drawIndexedPrimitives(type: .triangle, indexCount: CurlMesh.indices.count,
                                      indexType: .uint16, indexBuffer: indices, indexBufferOffset: 0)
        encoder.endEncoding()
        command.addCompletedHandler { [free] _ in free.signal() }
        command.present(drawable)
        command.commit()
    }
}

struct PaperSurface: UIViewRepresentable {
    let renderer: PaperRenderer
    let mesh: CurlMesh
    let front: MTLTexture
    let back: MTLTexture

    final class SheetView: MTKView {
        var surface: PaperSurface?
        override func draw(_ rect: CGRect) {
            guard let surface else { return }
            surface.renderer.draw(surface.mesh, front: surface.front, back: surface.back, in: self)
        }
    }

    func makeUIView(context: Context) -> SheetView {
        let view = SheetView(frame: .zero, device: renderer.device)
        view.isPaused = true
        view.enableSetNeedsDisplay = true
        view.colorPixelFormat = .bgra8Unorm_srgb
        view.depthStencilPixelFormat = .depth32Float
        view.clearColor = MTLClearColorMake(0, 0, 0, 0)
        view.isOpaque = false
        view.backgroundColor = .clear
        view.isUserInteractionEnabled = false
        return view
    }

    func updateUIView(_ view: SheetView, context: Context) {
        view.surface = self
        view.setNeedsDisplay()
    }
}
