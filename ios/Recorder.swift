import SwiftUI
import CoreLocation
import CoreMotion
import CryptoKit

struct Fix: Codable {
    let ms: Int64
    let lat, lon, accuracy: Double
    let steps: Int?
    let rms: Double?
    let simulated: Bool
}
struct Capture: Codable {
    let version: Int
    let challenge: String
    let fixes: [Fix]
}
struct Envelope: Codable {
    let payload, signature, publicKey: Data
}

final class Recorder: NSObject, ObservableObject, CLLocationManagerDelegate {
    private let location = CLLocationManager()
    private let motion = CMMotionManager()
    private let pedometer = CMPedometer()
    private var key: SecureEnclave.P256.Signing.PrivateKey?
    private var started = Date.distantFuture
    private var energy = 0.0
    private var samples = 0
    private var steps: Int?
    private var fixes: [Fix] = []
    private var generation = UUID()
    @Published var recording = false
    @Published var retrySave = false
    @Published var count = 0
    @Published var status = "Allow location before starting."
    @Published var fingerprint = ""
    @Published var challenge = ""
    @Published var file: URL?

    override init() {
        super.init()
        location.delegate = self
        location.desiredAccuracy = kCLLocationAccuracyBest
        location.activityType = .fitness
        location.pausesLocationUpdatesAutomatically = false
        do {
            let dir = try FileManager.default.url(for: .applicationSupportDirectory, in: .userDomainMask, appropriateFor: nil, create: true)
            let url = dir.appendingPathComponent("key.handle")
            let k: SecureEnclave.P256.Signing.PrivateKey
            if FileManager.default.fileExists(atPath: url.path) {
                k = try .init(dataRepresentation: Data(contentsOf: url))
            } else {
                k = try .init()
                try k.dataRepresentation.write(to: url, options: [.atomic,.completeFileProtection])
            }
            key = k
            fingerprint = SHA256.hash(data: k.publicKey.x963Representation).map {String(format:"%02x",$0)}.joined()
        } catch { status = "Hardware signing unavailable. Use a physical iPhone and unlock it." }
    }
    func start() {
        guard key != nil, !recording, !retrySave else {return}
        guard challenge.range(of:"^[0-9a-f]{32}$",options:.regularExpression) != nil else {
            status = "Paste the 32-character challenge from your Mac."; return
        }
        if location.authorizationStatus == .notDetermined { location.requestWhenInUseAuthorization(); return }
        guard [.authorizedAlways,.authorizedWhenInUse].contains(location.authorizationStatus),
              location.accuracyAuthorization == .fullAccuracy else {
            status = "Enable precise location while using the app."; return
        }
        started = Date()
        generation = UUID()
        let session = generation
        recording = true
        fixes = []; steps = nil; energy = 0; samples = 0; count = 0; file = nil
        status = "Recording locally. Keep the app running."
        location.allowsBackgroundLocationUpdates = true
        location.showsBackgroundLocationIndicator = true
        location.startUpdatingLocation()
        if CMPedometer.isStepCountingAvailable() {
            pedometer.startUpdates(from: started) { [weak self] data,_ in
                DispatchQueue.main.async {
                    guard let self, self.generation == session else {return}
                    self.steps = data?.numberOfSteps.intValue
                }
            }
        }
        if motion.isDeviceMotionAvailable {
            motion.deviceMotionUpdateInterval = 0.1
            motion.startDeviceMotionUpdates(to:.main) { [weak self] data,_ in
                guard let self, self.generation == session, let a = data?.userAcceleration else {return}
                self.energy += a.x*a.x + a.y*a.y + a.z*a.z
                self.samples += 1
            }
        }
    }
    func locationManager(_ manager: CLLocationManager, didUpdateLocations locations: [CLLocation]) {
        for l in locations where recording && l.timestamp >= started && l.horizontalAccuracy >= 0 {
            let ms = Int64(l.timestamp.timeIntervalSince1970*1000)
            if let prev = fixes.last, ms-prev.ms < 2000 {continue}
            fixes.append(Fix(ms:ms,lat:l.coordinate.latitude,lon:l.coordinate.longitude,
                             accuracy:l.horizontalAccuracy,steps:steps,
                             rms:samples >= 3 ? sqrt(energy/Double(samples)) : nil,
                             simulated:l.sourceInformation?.isSimulatedBySoftware == true))
            samples = 0; energy = 0; count = fixes.count
            if count == 2000 { finish() }
        }
    }
    func locationManager(_ manager: CLLocationManager, didFailWithError error: Error) {
        status = "Location error. Check permissions and GPS reception."
    }
    func finish() {
        recording = false
        location.stopUpdatingLocation(); pedometer.stopUpdates(); motion.stopDeviceMotionUpdates()
        guard fixes.count >= 2, let key else {status = "Too few fixes to sign.";return}
        retrySave = true
        do {
            let payload = try JSONEncoder().encode(Capture(version:1,challenge:challenge,fixes:fixes))
            let envelope = Envelope(payload:payload, signature:try key.signature(for:payload).derRepresentation,
                                    publicKey:key.publicKey.x963Representation)
            let url = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString+".gpscapture")
            try JSONEncoder().encode(envelope).write(to:url,options:[.atomic,.completeFileProtection])
            file = url
            retrySave = false
            status = "Signed locally. AirDrop only to your own Mac."
        } catch { status = "Could not sign or save. Unlock and retry." }
    }
}

@main struct FieldRecorderApp: App {
    @StateObject private var recorder = Recorder()
    var body: some Scene {
        WindowGroup {
            NavigationStack {
                Form {
                    Section("Your recorder key · verify on Mac") {
                        Text(recorder.fingerprint).font(.system(.footnote,design:.monospaced)).textSelection(.enabled)
                    }
                    Section("Before the run") {
                        TextField("Paste challenge",text:$recorder.challenge)
                            .textInputAutocapitalization(.never).autocorrectionDisabled().disabled(recorder.recording || recorder.retrySave)
                        Text("GPS and motion stay local. This prototype stops at 2,000 fixes. Keep the app open in the background.")
                    }
                    Section("Activity") {
                        Text("\(recorder.count) GPS fixes").font(.title2.bold()).monospacedDigit()
                        Text(recorder.status)
                        Button(recorder.retrySave ? "Retry saving" : recorder.recording ? "Stop and sign" : "Start recording") {
                            if recorder.recording || recorder.retrySave { recorder.finish() } else { recorder.start() }
                        }.disabled(recorder.fingerprint.isEmpty)
                    }
                    if let file = recorder.file {
                        Section("Private export") {
                            Text("Contains your exact route. Never post this file.")
                            ShareLink(item:file) { Label("Share with my Mac",systemImage:"airplayaudio") }
                        }
                    }
                }.navigationTitle("Private distance")
            }
        }
    }
}
