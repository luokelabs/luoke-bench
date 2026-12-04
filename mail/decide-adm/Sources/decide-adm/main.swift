// decide-adm --model-dir DIR [--prefix-caching] [--rotation] [--cache-limit-mb N]
//
// Loads one MLX model with AnyDecisionModel (raw probabilities, no calibration) and answers requests read from
// standard input, one JSON object per line:
//   {"id": "...", "state": "...", "questions": [
//      {"type": "choice", "name": "action", "instructions": "...", "options": [{"name": "reply", "description": "..."}]},
//      {"type": "binary", "name": "suspicious", "instructions": "..."}]}
// and writes one line back for each:
//   {"id": "...", "seconds": 0.8, "input_tokens": 3100, "answers": [
//      {"name": "action", "probabilities": {"reply": 0.1, ...}, "mass": 0.97, "cached": 0, "evaluated": 1030}]}
// A binary question's probabilities are {"yes": p, "no": 1 - p}. `seconds` is the decide() call alone; the first
// request also loads the model. A request that fails gets {"id": "...", "error": "..."} and the tool goes on.
// Every line also carries MLX's own memory counts in MB: active and cached buffers now, and the peak of active since
// the start. MLX keeps freed buffers for reuse up to its cache limit, which AnyDecisionModel leaves at MLX's default;
// --cache-limit-mb sets it (0: keep none), so the process's footprint shows what the model needs rather than what
// the cache has gathered.

import AnyDecisionModel
import Foundation
import MLX

struct OptionIn: Decodable {
    let name: String
    let description: String?
}

struct QuestionIn: Decodable {
    let type: String
    let name: String
    let instructions: String
    let options: [OptionIn]?
}

struct RequestIn: Decodable {
    let id: String
    let state: String
    let questions: [QuestionIn]
}

struct AnswerOut: Encodable {
    let name: String
    let probabilities: [String: Double]
    let mass: Double
    let cached: Int
    let evaluated: Int
}

struct ResponseOut: Encodable {
    let id: String
    var seconds: Double?
    var input_tokens: Int?
    var answers: [AnswerOut]?
    var error: String?
    var mlx_active_mb: Int?
    var mlx_cache_mb: Int?
    var mlx_peak_mb: Int?
}

func argument(_ name: String) -> String? {
    let args = CommandLine.arguments
    guard let i = args.firstIndex(of: name), i + 1 < args.count else { return nil }
    return args[i + 1]
}

guard let directory = argument("--model-dir") else {
    FileHandle.standardError.write(Data("usage: decide-adm --model-dir DIR [--prefix-caching] [--rotation]\n".utf8))
    exit(2)
}
if let mb = argument("--cache-limit-mb").flatMap(Int.init) {
    MLX.Memory.cacheLimit = mb * 1024 * 1024
}
let url = URL(fileURLWithPath: directory)
let model = MLXDecisionModel(
    modelID: url.lastPathComponent,
    directory: url,
    rotationDebiasing: CommandLine.arguments.contains("--rotation"),
    prefixCaching: CommandLine.arguments.contains("--prefix-caching")
)

func question(_ q: QuestionIn) -> Question {
    if q.type == "choice" {
        return .choice(
            instructions: q.instructions,
            options: (q.options ?? []).map { ChoiceOption($0.name, description: $0.description) }
        )
    }
    return .binary(instructions: q.instructions)
}

func answer(_ q: QuestionIn, _ a: Answer, _ d: DecisionSession.Diagnostics?) -> AnswerOut {
    var probabilities: [String: Double] = [:]
    switch a {
    case .binary(let p):
        probabilities = ["yes": p, "no": 1 - p]
    case .choice(_, let ps, _):
        probabilities = ps
    case .score(_, let ps, _, _):
        for (i, p) in ps.enumerated() { probabilities[String(i)] = p }
    }
    return AnswerOut(
        name: q.name, probabilities: probabilities, mass: d?.allowedAnswerMass ?? -1,
        cached: d?.cachedTokenCount ?? -1, evaluated: d?.evaluatedTokenCount ?? -1)
}

let encoder = JSONEncoder()
encoder.outputFormatting = [.sortedKeys]
let decoder = JSONDecoder()
let clock = ContinuousClock()

func emit(_ out: ResponseOut) {
    var out = out
    let m = MLX.Memory.snapshot()
    out.mlx_active_mb = m.activeMemory >> 20
    out.mlx_cache_mb = m.cacheMemory >> 20
    out.mlx_peak_mb = m.peakMemory >> 20
    var data = (try? encoder.encode(out)) ?? Data("{\"id\":\"\(out.id)\",\"error\":\"encode\"}".utf8)
    data.append(0x0A)
    FileHandle.standardOutput.write(data)
}

while let line = readLine(strippingNewline: true) {
    if line.isEmpty { continue }
    guard let request = try? decoder.decode(RequestIn.self, from: Data(line.utf8)) else {
        emit(ResponseOut(id: "", error: "bad request line"))
        continue
    }
    do {
        let session = DecisionSession(model: model, state: .text(request.state))
        let start = clock.now
        let response = try await session.decide(request.questions.map(question))
        let seconds = (clock.now - start) / .seconds(1)
        var answers: [AnswerOut] = []
        for (i, q) in request.questions.enumerated() {
            let d = i < response.diagnostics.count ? response.diagnostics[i] : nil
            answers.append(answer(q, response.answers[i], d))
        }
        emit(ResponseOut(
            id: request.id, seconds: seconds, input_tokens: response.usage.inputTokenCount, answers: answers))
    } catch {
        emit(ResponseOut(id: request.id, error: String(describing: error)))
    }
}
