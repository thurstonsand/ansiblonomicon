import WebKit
import AppKit
// wk URL runs width height: loads the page in a WKWebView, as the HA app does, a fresh process page each time but one disk cache
let a = CommandLine.arguments
let app = NSApplication.shared; app.setActivationPolicy(.accessory)
final class D: NSObject, WKNavigationDelegate, WKScriptMessageHandler {
  var web: WKWebView!, win: NSWindow!, n = 0
  let runs = Int(a[2])!
  func go() {
    let c = WKWebViewConfiguration(); c.websiteDataStore = ProcessInfo.processInfo.environment["EPH"] != nil ? .nonPersistent() : .default(); c.userContentController.add(self, name: "out")
    if a.count > 5 { c.userContentController.addUserScript(WKUserScript(source: try! String(contentsOfFile: a[5], encoding: .utf8), injectionTime: .atDocumentStart, forMainFrameOnly: true)) }
    win = NSWindow(contentRect: NSRect(x: 0, y: 0, width: Int(a[3])!, height: Int(a[4])!), styleMask: [.titled], backing: .buffered, defer: false)
    web = WKWebView(frame: win.contentView!.bounds, configuration: c); web.navigationDelegate = self
    win.contentView!.addSubview(web); win.orderFrontRegardless()
    web.load(URLRequest(url: URL(string: a[1])!))
  }
  func userContentController(_ u: WKUserContentController, didReceive m: WKScriptMessage) {
    print("\(m.body)"); fflush(stdout)
    if "\(m.body)".hasPrefix("END") { n += 1; win.orderOut(nil); web.configuration.userContentController.removeAllScriptMessageHandlers(); web.removeFromSuperview(); if n >= runs { exit(0) }; DispatchQueue.main.asyncAfter(deadline: .now() + 1) { self.go() } }
  }
}
let d = D(); d.go(); app.run()
