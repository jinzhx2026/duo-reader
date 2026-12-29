// Independently executable synthetic schema model. Does not execute Swift,
// Foundation, Codable, UserDefaults, authority transactions or native UI.
const fail = (name) => { throw new Error(name); };
const utf8 = (s) => Array.from(encodeURIComponent(s).matchAll(/%([0-9A-F]{2})|([^%])/g),
    m => m[1] ? parseInt(m[1], 16) : m[2].charCodeAt(0));
const decodeBytes = (bytes) => {
    try { return decodeURIComponent(bytes.map(b => "%" + b.toString(16).padStart(2, "0")).join("")); }
    catch { fail("malformed"); }
};
const exactString = s => {
    for (let n = 0; n < s.length; n++) {
        const c = s.charCodeAt(n);
        if (c >= 0xd800 && c <= 0xdbff) {
            const next = s.charCodeAt(++n);
            if (!(next >= 0xdc00 && next <= 0xdfff)) fail("malformed");
        } else if (c >= 0xdc00 && c <= 0xdfff) fail("malformed");
    }
    return s;
};

function parse(raw) {
    let p = 0, remaining = 2_000_000;
    const space = () => { while (p < raw.length && /[ \t\r\n]/.test(raw[p])) p++; };
    const eat = token => raw.startsWith(token, p) ? (p += token.length, true) : false;
    const require = token => { if (!eat(token)) fail("malformed"); };
    function quoted() {
        const start = p;
        require('"');
        while (p < raw.length) {
            const c = raw[p++];
            if (c === '"') {
                let decoded;
                try { decoded = JSON.parse(raw.slice(start, p)); }
                catch { fail("malformed"); }
                return exactString(decoded);
            }
            if (c === "\\") {
                if (p >= raw.length) fail("malformed");
                p++;
            }
        }
        fail("malformed");
    }
    function object(depth) {
        require("{"); space();
        const members = new Map(), normalized = new Set();
        if (eat("}")) return ["o", []];
        while (true) {
            space();
            const key = quoted();
            if (members.has(key)) fail("duplicateMember");
            if (normalized.has(key.normalize("NFC"))) fail("ambiguousMember");
            normalized.add(key.normalize("NFC"));
            space(); require(":");
            members.set(key, value(depth + 1));
            space();
            if (eat("}")) return ["o", [...members].sort(([a],[b]) => a < b ? -1 : a > b ? 1 : 0)];
            require(",");
        }
    }
    function array(depth) {
        require("["); space();
        const items = [];
        if (eat("]")) return ["a", items];
        while (true) {
            items.push(value(depth + 1)); space();
            if (eat("]")) return ["a", items];
            require(",");
        }
    }
    function value(depth) {
        if (depth > 32 || --remaining < 0) fail("resourceLimit");
        space();
        if (raw[p] === "{") return object(depth);
        if (raw[p] === "[") return array(depth);
        if (raw[p] === '"') return ["s", quoted()];
        if (eat("true")) return ["b", true];
        if (eat("false")) return ["b", false];
        if (eat("null")) return ["n"];
        if (raw[p] === "-" || /^[0-9]$/.test(raw[p] || "")) {
            const match = /^-?(?:0|[1-9][0-9]*)/.exec(raw.slice(p));
            if (!match) fail("malformed");
            const token = match[0];
            p += token.length;
            if (/^[0-9.eE]$/.test(raw[p] || "")) fail("unsupportedInteger");
            const integer = BigInt(token);
            if (integer < -(1n << 63n) || integer > (1n << 63n)-1n ||
                integer.toString() !== token) fail("unsupportedInteger");
            return ["i", token];
        }
        fail("malformed");
    }
    const root = value(0); space();
    if (p !== raw.length) fail("malformed");
    if (root[0] !== "o") fail("schemaMismatch");
    const annotationMap = new Map(root[1]).get("annotations");
    if (annotationMap && annotationMap[0] !== "n") {
        if (annotationMap[0] !== "o") fail("schemaMismatch");
        for (const [key] of annotationMap[1]) {
            if (!/^-?(0|[1-9]\d*)$/.test(key)) fail("schemaMismatch");
            const number = BigInt(key);
            if (number < -(1n << 63n) || number > (1n << 63n)-1n || number.toString() !== key)
                fail("schemaMismatch");
        }
    }
    for (const pair of root[1]) {
        if (pair[0] !== "bookmarks" && pair[0] !== "visited") continue;
        if (pair[1][0] !== "a" || pair[1][1].some(v => v[0] !== "i")) fail("schemaMismatch");
        const members = pair[1][1].map(v => v[1]);
        if (new Set(members).size !== members.length) fail("duplicateSetMember");
        members.sort((a,b) => BigInt(a) < BigInt(b) ? -1 : BigInt(a) > BigInt(b) ? 1 : 0);
        pair[1] = ["a",members.map(s => ["i",s])];
    }
    return root;
}

// Independent source-shaped projection of synthesized Codable fields. Unknown
// fields and explicit optional nulls would be dropped, so equality refuses
// them. Exact Foundation behavior is deliberately left to the Swift fixtures.
const annotation = {req:{text:"s",important:"b",quote:"s"},opt:{subject:"s",evidenceTerms:["array","s"],capturedRevision:"s"}};
const extract = {req:{index:"i",text:"s",terms:["array","s"]},opt:{capturedRevision:"s",dwellRevision:"s"}};
const passage = {req:{edition:"s",chapter:"s",revision:"s",offset:"i",quote:"s",before:"s",after:"s"},opt:{}};
const record = {req:{page:"i",bookmarks:["array","i"]},opt:{
    continuous:"b",flowPosition:"s",flowPoints:"i",paragraphCount:"i",extracts:["array",extract],
    savedPassages:["array",passage],visited:["array","i"],annotations:["intDictionary",annotation]
}};
function projected(value, schema) {
    if (typeof schema === "string") {
        if (value[0] !== schema) fail("schemaMismatch");
        return value;
    }
    if (Array.isArray(schema)) {
        if (schema[0] === "array") {
            if (value[0] !== "a") fail("schemaMismatch");
            return ["a",value[1].map(v=>projected(v,schema[1]))];
        }
        if (schema[0] !== "intDictionary" || value[0] !== "o") fail("schemaMismatch");
        const pairs = value[1].map(([key,item]) => {
            if (!/^-?(0|[1-9]\d*)$/.test(key) || BigInt(key).toString() !== key) fail("schemaMismatch");
            return [key, projected(item,schema[1])];
        });
        return ["o",pairs];
    }
    if (value[0] !== "o") fail("schemaMismatch");
    const input = new Map(value[1]);
    const out = [];
    for (const [key,kind] of Object.entries(schema.req)) {
        if (!input.has(key)) fail("schemaMismatch");
        out.push([key,projected(input.get(key),kind)]);
    }
    for (const [key,kind] of Object.entries(schema.opt)) {
        if (input.has(key) && input.get(key)[0] !== "n") out.push([key,projected(input.get(key),kind)]);
    }
    return ["o",out.sort(([a],[b]) => a < b ? -1 : a > b ? 1 : 0)];
}
function admit(raw) {
    const before = parse(raw), after = projected(before,record);
    if (JSON.stringify(before) !== JSON.stringify(after)) fail("lossyRoundTrip");
    return after;
}
function verify(fixtures) {
    const results = [];
    for (const fixture of fixtures) {
        let observed;
        try {
            const root = admit(fixture.raw === undefined ? decodeBytes(fixture.bytes) : fixture.raw);
            if (fixture.quoteUTF8) {
                const annotations = new Map(root[1]).get("annotations");
                const note = new Map(annotations[1]).get("0");
                const quote = new Map(note[1]).get("quote")[1];
                if (JSON.stringify(utf8(quote)) !== JSON.stringify(fixture.quoteUTF8)) fail("quoteBytesChanged");
            }
            observed = "accept";
        } catch(e) { observed = String(e.message); }
        const passed = fixture.expected === observed || (fixture.expected === "reject" && observed !== "accept");
        results.push([fixture.name, fixture.expected, observed, passed]);
    }
    return results;
}
export { verify };
