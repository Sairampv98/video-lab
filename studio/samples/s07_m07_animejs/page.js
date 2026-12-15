// node_modules/animejs/dist/modules/core/consts.js
var isBrowser = typeof window !== "undefined";
var win = isBrowser ? (
  /** @type {AnimeJSWindow} */
  /** @type {unknown} */
  window
) : null;
var doc = isBrowser ? document : null;
var tweenTypes = {
  OBJECT: 0,
  ATTRIBUTE: 1,
  CSS: 2,
  TRANSFORM: 3,
  CSS_VAR: 4
};
var valueTypes = {
  NUMBER: 0,
  UNIT: 1,
  COLOR: 2,
  COMPLEX: 3
};
var tickModes = {
  NONE: 0,
  AUTO: 1,
  FORCE: 2
};
var overrideTypes = {
  NONE: 0,
  // A timeline child that waits for its property or has given it to a later child
  TIMELINE: 1,
  // Replaced for good by a later animation, or muted
  PERMANENT: 2
};
var compositionTypes = {
  replace: 0,
  none: 1,
  blend: 2,
  // Mark a muted tween, it joins no sibling list and render skips it through _isOverridden.
  // Keep the mute check out of render, which runs on every frame.
  muted: 3
};
var compositionNames = {
  replace: compositionTypes.replace,
  none: compositionTypes.none,
  blend: compositionTypes.blend
};
var isDomSymbol = /* @__PURE__ */ Symbol();
var isSvgSymbol = /* @__PURE__ */ Symbol();
var transformsSymbol = /* @__PURE__ */ Symbol();
var proxyTargetSymbol = /* @__PURE__ */ Symbol();
var replaceLookupsSymbol = /* @__PURE__ */ Symbol();
var lookupsOwnerSymbol = /* @__PURE__ */ Symbol();
var noOriginalValueSymbol = /* @__PURE__ */ Symbol();
var minValue = 1e-7;
var timeTolerance = 5e-8;
var maxValue = 1e12;
var K = 1e3;
var maxFps = 240;
var emptyString = "";
var cssVarPrefix = "var(";
var emptyArray = [];
var shortTransforms = /* @__PURE__ */ new Map([["x", "translateX"], ["y", "translateY"], ["z", "translateZ"]]);
var validTransforms = [
  "perspective",
  "translateX",
  "translateY",
  "translateZ",
  "rotate",
  "rotateX",
  "rotateY",
  "rotateZ",
  "scale",
  "scaleX",
  "scaleY",
  "scaleZ",
  "skew",
  "skewX",
  "skewY"
];
var noop = () => {
};
var noopModifier = (v) => v;
var validRgbHslRgx = /\)\s*[-.\d]/;
var hexTestRgx = /(^#([\da-f]{3}){1,2}$)|(^#([\da-f]{4}){1,2}$)/i;
var colorFunctionExecRgx = /\(\s*([^\s,/]+)[\s,]+([^\s,/]+)[\s,]+([^\s,/)]+)(?:[\s,/]+([^\s,/)]+))?(?:[\s,/]+([^\s,/)]+))?/;
var digitWithExponentRgx = /[-+]?\d*\.?\d+(?:e[-+]?\d)?/gi;
var unitsExecRgx = /^([-+]?\d*\.?\d+(?:e[-+]?\d+)?)([a-z]+|%)$/i;
var lowerCaseRgx = /([a-z])([A-Z])/g;
var relativeValuesExecRgx = /(\*=|\+=|-=)/;
var cssVariableMatchRgx = /var\(\s*(--[\w-]+)(?:\s*,\s*([^)]+))?\s*\)/;
var keywordTestRgx = /^[a-z]+$/i;

// node_modules/animejs/dist/modules/core/globals.js
var defaults = {
  id: null,
  keyframes: null,
  playbackEase: null,
  playbackRate: 1,
  frameRate: maxFps,
  loop: 0,
  reversed: false,
  alternate: false,
  autoplay: true,
  muted: false,
  persist: false,
  duration: K,
  delay: 0,
  loopDelay: 0,
  ease: "out(2)",
  composition: compositionTypes.replace,
  modifier: noopModifier,
  onBegin: noop,
  onBeforeUpdate: noop,
  onUpdate: noop,
  onLoop: noop,
  onPause: noop,
  onComplete: noop,
  onRender: noop
};
var scope = {
  /** @type {Scope} */
  current: null,
  /** @type {Document|DOMTarget} */
  root: doc
};
var globals = {
  /** @type {DefaultsParams} */
  defaults,
  /** @type {Number} */
  precision: 4,
  /** @type {Number} equals 1 in ms mode, 1000 in s mode */
  timeScale: 1,
  /** @type {Number} */
  tickThreshold: 200,
  /** @type {EditorGlobals|null} */
  editor: null
};
var makeTweakable = (type, name, fn) => function() {
  const result = fn.apply(null, arguments);
  const editor = globals.editor;
  return editor ? editor.createTweak(result, type, name, Array.prototype.slice.call(arguments)) : result;
};
var version = "5.0.1";
var globalVersions = { version, engine: null };
if (isBrowser) {
  if (!win.AnimeJS) win.AnimeJS = [];
  win.AnimeJS.push(globalVersions);
}

// node_modules/animejs/dist/modules/core/helpers.js
var toLowerCase = (str) => str.replace(lowerCaseRgx, "$1-$2").toLowerCase();
var stringStartsWith = (str, sub) => str.indexOf(sub) === 0;
var now = performance.now.bind(performance);
var isArr = Array.isArray;
var isObj = (a) => a && a.constructor === Object;
var isNum = (a) => typeof a === "number" && !isNaN(a);
var isStr = (a) => typeof a === "string";
var isFnc = (a) => typeof a === "function";
var isUnd = (a) => typeof a === "undefined";
var isNil = (a) => a == null;
var isSvg = (a) => isBrowser && a instanceof SVGElement;
var isHex = (a) => hexTestRgx.test(a);
var isRgb = (a) => stringStartsWith(a, "rgb");
var isHsl = (a) => stringStartsWith(a, "hsl");
var isOklab = (a) => stringStartsWith(a, "oklab(");
var isOklch = (a) => stringStartsWith(a, "oklch(");
var isColorFn = (a) => stringStartsWith(a, "color(");
var isCol = (a) => isHex(a) || (isRgb(a) || isHsl(a) || isOklab(a) || isOklch(a) || isColorFn(a)) && (a[a.length - 1] === ")" || !validRgbHslRgx.test(a));
var isKey = (a) => !globals.defaults.hasOwnProperty(a);
var svgCssReservedProperties = ["opacity", "rotate", "overflow", "color"];
var isValidSVGAttribute = (el, propertyName) => {
  if (svgCssReservedProperties.includes(propertyName)) return false;
  if (el.getAttribute(propertyName) || propertyName in el) {
    if (propertyName === "scale") {
      const elParentNode = (
        /** @type {SVGGeometryElement} */
        /** @type {DOMTarget} */
        el.parentNode
      );
      return elParentNode && elParentNode.tagName === "filter";
    }
    return true;
  }
};
var parseNumber = (str) => isStr(str) ? parseFloat(
  /** @type {String} */
  str
) : (
  /** @type {Number} */
  str
);
var pow = Math.pow;
var sqrt = Math.sqrt;
var sin = Math.sin;
var cos = Math.cos;
var abs = Math.abs;
var floor = Math.floor;
var asin = Math.asin;
var max = Math.max;
var min = Math.min;
var PI = Math.PI;
var _round = Math.round;
var clamp = (v, min2, max2) => v < min2 ? min2 : v > max2 ? max2 : v;
var powersOfTen = [1, 10, 100, 1e3, 1e4, 1e5, 1e6, 1e7, 1e8, 1e9, 1e10, 1e11, 1e12];
var round = (v, decimalLength) => {
  if (decimalLength < 0) return v;
  if (!decimalLength) return _round(v);
  const p = powersOfTen[decimalLength] || 10 ** decimalLength;
  return _round(v * p) / p;
};
var lerp = (start, end, factor) => factor === 1 ? end : factor === 0 ? start : start + (end - start) * factor;
var clampInfinity = (v) => v === Infinity ? maxValue : v === -Infinity ? -maxValue : v;
var roundTime = (v) => abs(v) < minValue ? v : round(v, 7);
var normalizeTime = (v) => v <= 0 ? minValue : clampInfinity(roundTime(v));
var getTotalDuration = (iterationDuration, loopDelay, iterationCount) => clampInfinity(iterationCount > 1 ? round((iterationDuration + loopDelay) * iterationCount - loopDelay, 7) : iterationDuration) || minValue;
var timeSettings = globals;
var toMs = (time) => _round(time * timeSettings.timeScale * 1e7) / 1e7;
var fromMs = (time) => time / timeSettings.timeScale;
var cloneArray = (a) => isArr(a) ? [...a] : a;
var mergeObjects = (o1, o2) => {
  const merged = (
    /** @type {T & U} */
    { ...o1 }
  );
  for (let p in o2) {
    const o1p = (
      /** @type {T & U} */
      o1[p]
    );
    merged[p] = isUnd(o1p) ? (
      /** @type {T & U} */
      o2[p]
    ) : o1p;
  }
  return merged;
};
var resolvingCompletion = null;
function completionThen(callback = noopModifier) {
  const instance = this;
  return new Promise((resolve, reject) => {
    if (
      /** @type {Timer} */
      instance.muted
    ) return;
    const onResolve = () => {
      const previous = resolvingCompletion;
      resolvingCompletion = instance;
      try {
        resolve(callback(instance));
      } catch (error) {
        reject(error);
      }
      resolvingCompletion = previous;
    };
    if (instance.completed) {
      onResolve();
    } else {
      if (instance._resolve === noop) {
        const callbacks = [];
        instance._resolve = (listener) => {
          if (isFnc(listener)) {
            callbacks.push(listener);
          } else {
            listener._resolve = noop;
            for (let i = 0, l = callbacks.length; i < l; i++) callbacks[i]();
          }
        };
      }
      instance._resolve(onResolve);
    }
  });
}
var getCompletionThen = (instance) => resolvingCompletion === instance ? null : completionThen;
var forEachChildren = (parent, callback, reverse) => {
  let next = reverse ? parent._tail : parent._head;
  while (next) {
    const currentNext = reverse ? next._prev : next._next;
    callback(next);
    next = currentNext;
  }
};
var removeChild = (parent, child) => {
  const prev = child._prev;
  const next = child._next;
  prev ? prev._next = next : parent._head = next;
  next ? next._prev = prev : parent._tail = prev;
  child._prev = null;
  child._next = null;
};
var addChild = (parent, child, sortMethod) => {
  let prev = parent._tail;
  while (prev && sortMethod && sortMethod(prev, child)) prev = prev._prev;
  const next = prev ? prev._next : parent._head;
  prev ? prev._next = child : parent._head = child;
  next ? next._prev = child : parent._tail = child;
  child._prev = prev;
  child._next = next;
};

// node_modules/animejs/dist/modules/core/transforms.js
var parseInlineTransforms = (target, propName, inlineValueStore2) => {
  const inlineTransforms = target.style.transform;
  if (inlineTransforms) {
    const cachedTransforms = target[transformsSymbol];
    let pos = 0;
    const len = inlineTransforms.length;
    while (pos < len) {
      while (pos < len && inlineTransforms.charCodeAt(pos) === 32) pos++;
      if (pos >= len) break;
      const nameStart = pos;
      while (pos < len && inlineTransforms.charCodeAt(pos) !== 40) pos++;
      if (pos >= len) break;
      const name = inlineTransforms.substring(nameStart, pos);
      let depth = 1;
      const valueStart = pos + 1;
      let c1 = -1, c2 = -1;
      pos++;
      while (pos < len && depth > 0) {
        const c = inlineTransforms.charCodeAt(pos);
        if (c === 40) depth++;
        else if (c === 41) depth--;
        else if (c === 44 && depth === 1) {
          if (c1 === -1) c1 = pos;
          else if (c2 === -1) c2 = pos;
        }
        pos++;
      }
      const valueEnd = pos - 1;
      const axes = name === "translate" || name === "translate3d" ? "translate" : name === "scale" || name === "scale3d" ? "scale" : null;
      if (!axes) {
        cachedTransforms[name] = inlineTransforms.substring(valueStart, valueEnd);
      } else if (c1 === -1) {
        cachedTransforms[axes === "scale" ? axes : "translateX"] = inlineTransforms.substring(valueStart, valueEnd).trim();
      } else {
        cachedTransforms[axes + "X"] = inlineTransforms.substring(valueStart, c1).trim();
        cachedTransforms[axes + "Y"] = inlineTransforms.substring(c1 + 1, c2 === -1 ? valueEnd : c2).trim();
        if (c2 !== -1) cachedTransforms[axes + "Z"] = inlineTransforms.substring(c2 + 1, valueEnd).trim();
      }
    }
    const cached = cachedTransforms[propName];
    if (!isUnd(cached)) {
      if (inlineValueStore2) inlineValueStore2.value = cached;
      return cached;
    }
  }
  return stringStartsWith(propName, "scale") ? "1" : stringStartsWith(propName, "rotate") || stringStartsWith(propName, "skew") ? "0deg" : "0px";
};
var buildTransformString = (props) => {
  let str = emptyString;
  if (props.perspective !== void 0) str += `perspective(${props.perspective}) `;
  const x = props.translateX;
  const y = props.translateY;
  const z = props.translateZ;
  if (x !== void 0 && y !== void 0) {
    str += z !== void 0 ? `translate3d(${x},${y},${z}) ` : `translate(${x},${y}) `;
  } else {
    if (x !== void 0) str += `translateX(${x}) `;
    if (y !== void 0) str += `translateY(${y}) `;
    if (z !== void 0) str += `translateZ(${z}) `;
  }
  if (props.rotate !== void 0) str += `rotate(${props.rotate}) `;
  if (props.rotateX !== void 0) str += `rotateX(${props.rotateX}) `;
  if (props.rotateY !== void 0) str += `rotateY(${props.rotateY}) `;
  if (props.rotateZ !== void 0) str += `rotateZ(${props.rotateZ}) `;
  if (props.rotate3d !== void 0) str += `rotate3d(${props.rotate3d}) `;
  const scale = props.scale;
  const sx = props.scaleX;
  const sy = props.scaleY;
  const sz = props.scaleZ;
  if (scale !== void 0) str += `scale(${scale}) `;
  if (scale === void 0 && sx !== void 0 && sy !== void 0) {
    str += sz !== void 0 ? `scale3d(${sx},${sy},${sz}) ` : `scale(${sx},${sy}) `;
  } else {
    if (sx !== void 0) str += `scaleX(${sx}) `;
    if (sy !== void 0) str += `scaleY(${sy}) `;
    if (sz !== void 0) str += `scaleZ(${sz}) `;
  }
  if (props.skew !== void 0) str += `skew(${props.skew}) `;
  if (props.skewX !== void 0) str += `skewX(${props.skewX}) `;
  if (props.skewY !== void 0) str += `skewY(${props.skewY}) `;
  if (props.matrix !== void 0) str += `matrix(${props.matrix}) `;
  if (props.matrix3d !== void 0) str += `matrix3d(${props.matrix3d}) `;
  return str;
};

// node_modules/animejs/dist/modules/adapters/registry.js
var adapters = [];
function resolveAdapterEntry(target, name) {
  if (!target) return null;
  const adapterCount = adapters.length;
  outer: for (let i = 0; i < adapterCount; i++) {
    const adapter = adapters[i];
    if (adapter.detect && !adapter.detect(target)) continue;
    const targetAdapters = adapter.targetAdapters;
    for (let j = 0, m = targetAdapters.length; j < m; j++) {
      const targetAdapter = targetAdapters[j];
      if (targetAdapter.detect(target)) {
        const entry = targetAdapter.props[name];
        if (entry && (!entry.gate || entry.gate(target))) return entry;
        break outer;
      }
    }
  }
  for (let i = 0; i < adapterCount; i++) {
    const adapter = adapters[i];
    if (adapter.detect && !adapter.detect(target)) continue;
    const resolvers = adapter.propertyResolvers;
    for (let j = 0, m = resolvers.length; j < m; j++) {
      const entry = resolvers[j](target, name);
      if (entry) return entry;
    }
  }
  return null;
}

// node_modules/animejs/dist/modules/core/colors.js
var hexToRgba = (hexValue) => {
  const hexLength = hexValue.length;
  const isShort = hexLength === 4 || hexLength === 5;
  return [
    +("0x" + hexValue[1] + hexValue[isShort ? 1 : 2]),
    +("0x" + hexValue[isShort ? 2 : 3] + hexValue[isShort ? 2 : 4]),
    +("0x" + hexValue[isShort ? 3 : 5] + hexValue[isShort ? 3 : 6]),
    hexLength === 5 || hexLength === 9 ? +(+("0x" + hexValue[isShort ? 4 : 7] + hexValue[isShort ? 4 : 8]) / 255).toFixed(3) : 1
  ];
};
var hue2rgb = (p, q, t) => {
  if (t < 0) t += 1;
  if (t > 1) t -= 1;
  return t < 1 / 6 ? p + (q - p) * 6 * t : t < 1 / 2 ? q : t < 2 / 3 ? p + (q - p) * (2 / 3 - t) * 6 : p;
};
var hslChannelsToRgba = (h, s, l, alpha) => {
  const q = l < 0.5 ? l * (1 + s) : l + s - l * s;
  const p = 2 * l - q;
  return [
    round(hue2rgb(p, q, h + 1 / 3) * 255, 0),
    round(hue2rgb(p, q, h) * 255, 0),
    round(hue2rgb(p, q, h - 1 / 3) * 255, 0),
    alpha
  ];
};
var srgbChannel = (c) => round(clamp(c, 0, 1) * 255, 0);
var linearToSrgbChannel = (linear) => {
  const c = clamp(linear, 0, 1);
  return srgbChannel(c <= 31308e-7 ? 12.92 * c : 1.055 * c ** (1 / 2.4) - 0.055);
};
var srgbToLinear = (c) => c <= 0.04045 ? c / 12.92 : ((c + 0.055) / 1.055) ** 2.4;
var oklabChannelsToRgba = (L, a, b, alpha) => {
  const l = (L + 0.3963377774 * a + 0.2158037573 * b) ** 3;
  const m = (L - 0.1055613458 * a - 0.0638541728 * b) ** 3;
  const s = (L - 0.0894841775 * a - 1.291485548 * b) ** 3;
  return [
    linearToSrgbChannel(4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s),
    linearToSrgbChannel(-1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s),
    linearToSrgbChannel(-0.0041960863 * l - 0.7034186147 * m + 1.707614701 * s),
    alpha
  ];
};
var parseChannel = (token, percentReference) => (token[token.length - 1] === "%" ? parseFloat(token) / 100 * percentReference : parseFloat(token)) || 0;
var clampedChannel = (token, reference) => clamp(parseChannel(token, reference), 0, reference);
var parseHue = (token) => parseChannel(token, 360) / (token.endsWith("turn") ? 1 : token.endsWith("grad") ? 400 : token.endsWith("rad") ? 2 * PI : 360);
var convertColorStringValuesToRgbaArray = (colorString) => {
  const tokens = colorFunctionExecRgx.exec(colorString);
  if (!tokens) return isHex(colorString) ? hexToRgba(colorString) : [0, 0, 0, 1];
  const first = isColorFn(colorString) ? 2 : 1;
  const t0 = tokens[first], t1 = tokens[first + 1], t2 = tokens[first + 2], t3 = tokens[first + 3];
  const alpha = isUnd(t3) ? 1 : clampedChannel(t3, 1);
  if (isRgb(colorString)) return [clampedChannel(t0, 255), clampedChannel(t1, 255), clampedChannel(t2, 255), alpha];
  if (isHsl(colorString)) return hslChannelsToRgba(parseHue(t0), clampedChannel(t1, 100) / 100, clampedChannel(t2, 100) / 100, alpha);
  if (isOklab(colorString)) return oklabChannelsToRgba(parseChannel(t0, 1), parseChannel(t1, 0.4), parseChannel(t2, 0.4), alpha);
  if (isOklch(colorString)) {
    const chroma = parseChannel(t1, 0.4);
    const hue = parseHue(t2) * 2 * PI;
    return oklabChannelsToRgba(parseChannel(t0, 1), chroma * cos(hue), chroma * sin(hue), alpha);
  }
  if (first === 2) {
    const space = tokens[1];
    const c0 = parseChannel(t0, 1), c1 = parseChannel(t1, 1), c2 = parseChannel(t2, 1);
    if (space === "srgb") return [srgbChannel(c0), srgbChannel(c1), srgbChannel(c2), alpha];
    if (space === "srgb-linear") return [linearToSrgbChannel(c0), linearToSrgbChannel(c1), linearToSrgbChannel(c2), alpha];
    if (space === "display-p3") {
      const r = srgbToLinear(c0), g = srgbToLinear(c1), b = srgbToLinear(c2);
      return [
        linearToSrgbChannel(1.2249401762805 * r - 0.2249401762805 * g),
        linearToSrgbChannel(-0.042056954709 * r + 1.042056954709 * g),
        linearToSrgbChannel(-0.01963755459 * r - 0.07863604555 * g + 1.09827360014 * b),
        alpha
      ];
    }
  }
  return [0, 0, 0, 1];
};

// node_modules/animejs/dist/modules/core/units.js
var angleUnitsMap = { "deg": 1, "rad": 180 / PI, "turn": 360 };
var convertedValuesCache = {};
var convertValueUnit = (el, currentNumber, currentUnit, unit, type, force = false) => {
  if (type === valueTypes.UNIT && currentUnit === unit) {
    return currentNumber;
  }
  const cachedKey = currentNumber + currentUnit + unit;
  const cached = convertedValuesCache[cachedKey];
  if (!isUnd(cached) && !force) {
    return cached;
  } else {
    let convertedValue;
    if (currentUnit in angleUnitsMap) {
      convertedValue = currentNumber * angleUnitsMap[currentUnit] / angleUnitsMap[unit];
    } else {
      const baseline = 100;
      const tempEl = (
        /** @type {DOMTarget} */
        el.cloneNode()
      );
      const parentNode = el.parentNode;
      const parentEl = parentNode && parentNode !== doc ? parentNode : doc.body;
      parentEl.appendChild(tempEl);
      const elStyle = tempEl.style;
      elStyle.cssText += "display:block;padding:0;border:0;min-width:0;max-width:none;flex:none;";
      elStyle.width = baseline + currentUnit;
      const currentUnitWidth = (
        /** @type {HTMLElement} */
        tempEl.offsetWidth || baseline
      );
      elStyle.width = baseline + unit;
      const newUnitWidth = (
        /** @type {HTMLElement} */
        tempEl.offsetWidth || baseline
      );
      const factor = currentUnitWidth / newUnitWidth;
      parentEl.removeChild(tempEl);
      convertedValue = factor * currentNumber;
    }
    convertedValuesCache[cachedKey] = convertedValue;
    return convertedValue;
  }
};

// node_modules/animejs/dist/modules/core/values.js
var decomposedOriginalValue = {
  t: valueTypes.NUMBER,
  n: 0,
  u: null,
  o: null,
  d: null,
  s: null
};
var setValue = (targetValue, defaultValue) => {
  return isUnd(targetValue) ? defaultValue : targetValue;
};
var resolveCssVar = (value, target) => {
  const match = value.match(cssVariableMatchRgx);
  const element = target[isDomSymbol] ? target : document.documentElement;
  let computed = getComputedStyle(
    /** @type {HTMLElement} */
    element
  )?.getPropertyValue(match[1]);
  if ((!computed || computed.trim() === emptyString) && match[2]) computed = match[2].trim();
  return computed || 0;
};
var getFunctionValue = (value, target, index, targets, prevTween) => {
  if (isFnc(value)) {
    const computed = (
      /** @type {Function} */
      value(target, index, targets, prevTween)
    );
    return !isNaN(+computed) ? +computed : computed || 0;
  }
  if (isStr(value) && stringStartsWith(value, cssVarPrefix)) {
    return resolveCssVar(
      /** @type {String} */
      value,
      target
    );
  }
  return value;
};
var getValueResolver = (value, target, index, targets, prevTween) => {
  return isFnc(value) || isStr(value) && stringStartsWith(value, cssVarPrefix) ? () => getFunctionValue(value, target, index, targets, prevTween) : null;
};
var getTweenType = (target, prop) => {
  return !target[isDomSymbol] ? tweenTypes.OBJECT : (
    // Handle SVG attributes
    target[isSvgSymbol] && isValidSVGAttribute(target, prop) ? tweenTypes.ATTRIBUTE : (
      // Handle CSS Transform properties differently than CSS to allow individual animations
      validTransforms.includes(prop) || shortTransforms.get(prop) ? tweenTypes.TRANSFORM : (
        // CSS variables
        stringStartsWith(prop, "--") ? tweenTypes.CSS_VAR : (
          // All other CSS properties
          prop in /** @type {DOMTarget} */
          target.style ? tweenTypes.CSS : (
            // Handle other DOM Attributes
            prop in target ? tweenTypes.OBJECT : tweenTypes.ATTRIBUTE
          )
        )
      )
    )
  );
};
var getCSSValue = (target, propName, inlineValueStore2) => {
  const inlineStyles = target.style[propName];
  if (inlineStyles && inlineValueStore2) {
    inlineValueStore2.value = inlineStyles;
  }
  const value = inlineStyles && (inlineStyles === "auto" || !keywordTestRgx.test(inlineStyles)) ? inlineStyles : getComputedStyle(target[proxyTargetSymbol] || target).getPropertyValue(propName);
  return value === "auto" ? "0" : value;
};
var getOriginalAnimatableValue = (target, propName, tweenType, inlineValueStore2) => {
  if (inlineValueStore2) inlineValueStore2.value = noOriginalValueSymbol;
  const type = !isUnd(tweenType) ? tweenType : getTweenType(target, propName);
  const adapterProp = resolveAdapterEntry(target, propName);
  if (adapterProp) {
    const value = adapterProp.get(target);
    if (inlineValueStore2) inlineValueStore2.value = value;
    return value == null ? 0 : value;
  }
  if (type === tweenTypes.OBJECT) {
    const value = target[propName];
    if (inlineValueStore2) inlineValueStore2.value = value;
    return value || 0;
  }
  if (type === tweenTypes.ATTRIBUTE) {
    const value = (
      /** @type {DOMTarget} */
      target.getAttribute(propName)
    );
    if (value && inlineValueStore2) inlineValueStore2.value = value;
    return value;
  }
  return type === tweenTypes.TRANSFORM ? parseInlineTransforms(
    /** @type {DOMTarget} */
    target,
    propName,
    inlineValueStore2
  ) : type === tweenTypes.CSS_VAR ? getCSSValue(
    /** @type {DOMTarget} */
    target,
    propName,
    inlineValueStore2
  ).trimStart() : getCSSValue(
    /** @type {DOMTarget} */
    target,
    propName,
    inlineValueStore2
  );
};
var getRelativeValue = (x, y, operator) => {
  return operator === "-" ? x - y : operator === "+" ? x + y : x * y;
};
var decomposeRawValue = (rawValue) => {
  let type = valueTypes.NUMBER;
  let number = 0;
  let unit = null;
  let operator = null;
  let numbers = null;
  let strings = null;
  if (rawValue) {
    const num = +rawValue;
    if (!isNaN(num)) {
      number = num;
    } else {
      let str = (
        /** @type {String} */
        rawValue
      );
      if (str[1] === "=") {
        operator = str[0];
        str = str.slice(2);
      }
      const unitMatch = str.includes(" ") ? false : unitsExecRgx.exec(str);
      if (unitMatch) {
        type = valueTypes.UNIT;
        number = +unitMatch[1];
        unit = unitMatch[2];
      } else if (operator) {
        number = +str;
      } else if (isCol(str)) {
        type = valueTypes.COLOR;
        numbers = convertColorStringValuesToRgbaArray(str);
      } else {
        const matchedNumbers = str.match(digitWithExponentRgx);
        type = valueTypes.COMPLEX;
        numbers = matchedNumbers ? matchedNumbers.map(Number) : [];
        strings = str.split(digitWithExponentRgx);
      }
    }
  }
  decomposedOriginalValue.t = type;
  decomposedOriginalValue.n = number;
  decomposedOriginalValue.u = unit;
  decomposedOriginalValue.o = operator;
  decomposedOriginalValue.d = numbers;
  decomposedOriginalValue.s = strings;
  return decomposedOriginalValue;
};
var setFromValue = (tween, value) => {
  const { t, n, u, o, d } = decomposeRawValue(value);
  if (d) tween._fromNumbers = tween._toNumbers.map((_, i) => isUnd(d[i]) ? 0 : d[i]);
  const number = o ? getRelativeValue(decomposeRawValue(getOriginalAnimatableValue(tween.target, tween.property, tween._tweenType)).n, n, o) : n;
  tween._fromNumber = u !== tween._unit && tween.target[isDomSymbol] ? convertValueUnit(
    /** @type {DOMTarget} */
    tween.target,
    number,
    u,
    tween._unit,
    t,
    true
  ) : number;
};
var decomposeTweenValue = (tween) => {
  decomposedOriginalValue.t = tween._valueType;
  decomposedOriginalValue.n = tween._toNumber;
  decomposedOriginalValue.u = tween._unit;
  decomposedOriginalValue.o = null;
  decomposedOriginalValue.d = cloneArray(tween._toNumbers);
  decomposedOriginalValue.s = cloneArray(tween._strings);
  return decomposedOriginalValue;
};
var composeComplexValue = (tween, progress, precision, stringify = true) => {
  const mod = tween._modifier;
  const fn = tween._fromNumbers;
  const tn = tween._toNumbers;
  const ns = tween._numbers;
  const l = tn.length;
  for (let j = 0; j < l; j++) {
    ns[j] = /** @type {Number} */
    mod(round(lerp(fn[j], tn[j], progress), precision));
  }
  if (!stringify) return;
  const ts = tween._strings;
  let v = ts[0];
  for (let j = 0; j < l; j++) {
    const n = ns[j];
    const s = ts[j + 1];
    v += `${s ? n + s : n}`;
  }
  return v;
};

// node_modules/animejs/dist/modules/core/render.js
var renderSimpleTweens = (tween, iterationTime, forcedRender, internalRender, hasSharedProgress, muteCallbacks) => {
  let hasRendered = 0;
  let sharedProgress = NaN;
  while (tween) {
    const tweenCurrentTime = tween._currentTime;
    const tweenChangeDuration = tween._changeDuration;
    const tweenStartTime = tween._startTime;
    if (forcedRender || (tweenCurrentTime !== tweenChangeDuration || iterationTime <= tweenStartTime + tweenChangeDuration) && (tweenCurrentTime !== 0 || iterationTime >= tweenStartTime)) {
      const tweenNewTime = clamp(iterationTime - tweenStartTime, 0, tweenChangeDuration);
      const tweenProgress = !hasSharedProgress ? tween._ease(tweenNewTime / tween._updateDuration) : sharedProgress === sharedProgress ? sharedProgress : sharedProgress = tween._ease(tweenNewTime / tween._updateDuration);
      const value = (
        /** @type {Number} */
        tween._modifier(lerp(tween._fromNumber, tween._toNumber, tweenProgress))
      );
      if (tween._composition !== compositionTypes.none) tween._number = value;
      if (internalRender) {
        tween._value = value;
      } else {
        tween._currentTime = tweenNewTime;
        if (tween._setter) tween._setter(tween.target, value, tween, muteCallbacks);
        else tween.target[tween.property] = value;
        hasRendered = 1;
      }
    }
    tween = tween._next;
  }
  return hasRendered;
};
var render = (tickable, time, muteCallbacks, internalRender, tickMode) => {
  const parent = tickable.parent;
  const duration = tickable._duration;
  const completed = tickable.completed;
  const iterationDuration = tickable._iterationDuration;
  const iterationCount = tickable.iterationCount;
  const _currentIteration = tickable._currentIteration;
  const _loopDelay = tickable._loopDelay;
  const _reversed = tickable._reversed;
  const _alternate = tickable._alternate;
  const _hasChildren = tickable._hasChildren;
  const tickableDelay = tickable._delay;
  const tickablePrevAbsoluteTime = tickable._currentTime;
  const tickableAbsoluteTime = +time;
  const tickableStartTime = tickableDelay > 0 ? -tickableDelay : 0;
  const tickablePrevTime = clamp(tickablePrevAbsoluteTime, tickableStartTime, duration);
  const tickableCurrentTime = clamp(tickableAbsoluteTime, tickableStartTime, duration);
  const deltaTime = tickableAbsoluteTime - tickablePrevAbsoluteTime;
  const isCurrentTimeAboveZero = tickableCurrentTime > 0;
  const isCurrentTimeEqualOrAboveDuration = tickableCurrentTime >= duration;
  const isSetter = duration <= minValue;
  const forcedTick = tickMode === tickModes.FORCE;
  let isOdd = 0;
  let iterationElapsedTime = tickableAbsoluteTime;
  let hasRendered = 0;
  if (iterationCount > 1) {
    const period = iterationDuration + _loopDelay;
    const iterationProgress = (tickableCurrentTime + _reversed * _loopDelay) / period;
    const currentIteration = min(~~(iterationProgress + abs(iterationProgress) * 1e-15), iterationCount - 1);
    tickable._currentIteration = isCurrentTimeEqualOrAboveDuration ? iterationCount - 1 : max(currentIteration, 0);
    isOdd = tickable._currentIteration % 2;
    iterationElapsedTime = tickableCurrentTime - currentIteration * period || 0;
  }
  const isReversed = _reversed ^ (_alternate && isOdd);
  const _ease = (
    /** @type {Renderable} */
    tickable._ease
  );
  let iterationTime = isCurrentTimeEqualOrAboveDuration ? isReversed ? 0 : duration : isReversed ? iterationDuration - iterationElapsedTime : iterationElapsedTime;
  if (_ease && iterationTime > 0 && iterationTime < iterationDuration) iterationTime = iterationDuration * _ease(iterationTime / iterationDuration) || 0;
  const isRunningBackwards = (parent ? parent.backwards : tickableAbsoluteTime < tickablePrevAbsoluteTime) ? !isReversed : !!isReversed;
  tickable._currentTime = tickableAbsoluteTime;
  tickable._iterationTime = iterationTime;
  tickable.backwards = isRunningBackwards;
  if (isCurrentTimeAboveZero && !tickable.began && !(parent && !parent.began)) {
    tickable.began = true;
    if (!muteCallbacks && !(parent && isRunningBackwards)) {
      tickable.onBegin(tickable);
    }
  } else if (tickableAbsoluteTime <= 0 && !_hasChildren) {
    tickable.began = false;
  }
  if (!muteCallbacks && !_hasChildren && isCurrentTimeAboveZero && tickable._currentIteration !== _currentIteration) {
    tickable.onLoop(tickable);
  }
  const renderStartTime = parent ? tickableStartTime : 0;
  const tickableLaterTime = tickableAbsoluteTime > tickablePrevAbsoluteTime ? tickableAbsoluteTime : tickablePrevAbsoluteTime;
  const tickableEarlierTime = tickableAbsoluteTime < tickablePrevAbsoluteTime ? tickableAbsoluteTime : tickablePrevAbsoluteTime;
  if (forcedTick || // Skip a move that stays before the start or past the end, it changes no value.
  // Render the end also on a frame that the frame rate skips.
  // Render a move back to the start on that frame too, the next update stays before the start and writes no value.
  (tickMode === tickModes.AUTO || isCurrentTimeEqualOrAboveDuration || !isCurrentTimeAboveZero && tickablePrevTime > 0) && tickableLaterTime >= renderStartTime && tickableEarlierTime <= duration) {
    const tickableSkippedTime = tickable._skippedTime;
    tickable._skippedTime = 0;
    const isPrevOrCurrentTimeAboveZero = isCurrentTimeAboveZero || tickablePrevTime > 0;
    if (isPrevOrCurrentTimeAboveZero) {
      tickable._deltaTime = tickableCurrentTime - tickablePrevTime + tickableSkippedTime;
      if (!muteCallbacks && tickable.onBeforeUpdate !== noop) {
        tickable.onBeforeUpdate(tickable);
        if (parent) parent.updateTakeovers(tickable._offset + (time + tickableDelay) / tickable._speed);
      }
    }
    if (!_hasChildren) {
      const forcedRender = forcedTick || (isRunningBackwards ? deltaTime * -1 : deltaTime) >= globals.tickThreshold;
      let tween = (
        /** @type {Tween} */
        /** @type {JSAnimation} */
        tickable._head
      );
      let tweenTarget;
      let tweenStyle;
      let tweenTargetTransforms;
      let tweenTargetTransformsProperties;
      let tweenTargetTransformsStyle;
      let tweenTransformsNeedUpdate = 0;
      const hasSharedProgress = (
        /** @type {JSAnimation} */
        tickable._hasSharedProgress
      );
      if (
        /** @type {JSAnimation} */
        tickable._hasSimpleTweens
      ) {
        hasRendered = /*#__NOINLINE__*/
        renderSimpleTweens(tween, iterationTime, forcedRender, internalRender, hasSharedProgress, muteCallbacks);
      } else {
        let sharedProgress = NaN;
        for (; tween; tween = tween._next) {
          if (!internalRender && (tween._isOverridden || iterationTime < tween._keyStart || iterationTime >= tween._keyEnd)) {
            tween._currentTime = NaN;
            continue;
          }
          const tweenComposition = tween._composition;
          const tweenHasComposition = tweenComposition !== compositionTypes.none;
          const tweenTimeFromStart = iterationTime - tween._startTime;
          const tweenNewTime = clamp(tweenTimeFromStart, 0, tween._changeDuration);
          if (internalRender || forcedRender || tweenNewTime !== tween._currentTime || tweenTimeFromStart === 0) {
            if (!internalRender) tween._currentTime = tweenNewTime;
            const tweenProgress = !hasSharedProgress ? tween._ease(tweenNewTime / tween._updateDuration) : sharedProgress === sharedProgress ? sharedProgress : sharedProgress = tween._ease(tweenNewTime / tween._updateDuration);
            const tweenModifier = tween._modifier;
            const tweenValueType = tween._valueType;
            const tweenType = tween._tweenType;
            const tweenIsObject = tweenType === tweenTypes.OBJECT;
            const tweenIsNumber = tweenValueType === valueTypes.NUMBER;
            const tweenPrecision = tweenIsNumber && tweenIsObject || tweenProgress === 0 || tweenProgress === 1 ? -1 : globals.precision;
            let value;
            let number;
            if (tweenIsNumber) {
              value = number = /** @type {Number} */
              tweenModifier(round(lerp(tween._fromNumber, tween._toNumber, tweenProgress), tweenPrecision));
            } else if (tweenValueType === valueTypes.UNIT) {
              number = /** @type {Number} */
              tweenModifier(round(lerp(tween._fromNumber, tween._toNumber, tweenProgress), tweenPrecision));
              value = `${number}${tween._unit}`;
            } else if (tweenValueType === valueTypes.COLOR) {
              const tweenNumbers = tween._numbers;
              const tweenFromNumbers = tween._fromNumbers;
              const tweenToNumbers = tween._toNumbers;
              const tweenRemaining = 1 - tweenProgress;
              const fromRed = tweenFromNumbers[0], fromGreen = tweenFromNumbers[1], fromBlue = tweenFromNumbers[2];
              const toRed = tweenToNumbers[0], toGreen = tweenToNumbers[1], toBlue = tweenToNumbers[2];
              tweenNumbers[0] = /** @type {Number} */
              tweenModifier(Math.sqrt(fromRed * fromRed * tweenRemaining + toRed * toRed * tweenProgress));
              tweenNumbers[1] = /** @type {Number} */
              tweenModifier(Math.sqrt(fromGreen * fromGreen * tweenRemaining + toGreen * toGreen * tweenProgress));
              tweenNumbers[2] = /** @type {Number} */
              tweenModifier(Math.sqrt(fromBlue * fromBlue * tweenRemaining + toBlue * toBlue * tweenProgress));
              tweenNumbers[3] = /** @type {Number} */
              tweenModifier(lerp(tweenFromNumbers[3], tweenToNumbers[3], tweenProgress));
              if (!tween._setter || internalRender) {
                value = `rgba(${round(tweenNumbers[0], 0)},${round(tweenNumbers[1], 0)},${round(tweenNumbers[2], 0)},${tweenNumbers[3]})`;
              }
            } else if (tweenValueType === valueTypes.COMPLEX) {
              value = composeComplexValue(tween, tweenProgress, tweenPrecision, !tween._setter || !!internalRender || tweenComposition === compositionTypes.blend);
            }
            if (tweenHasComposition) {
              tween._number = number;
            }
            if (!internalRender && tweenComposition !== compositionTypes.blend) {
              const tweenProperty = tween.property;
              tweenTarget = tween.target;
              if (tween._setter) {
                tween._setter(tweenTarget, number, tween, muteCallbacks);
              } else if (tweenIsObject) {
                tweenTarget[tweenProperty] = value;
              } else if (tweenType === tweenTypes.ATTRIBUTE) {
                tweenTarget.setAttribute(
                  tweenProperty,
                  /** @type {String} */
                  value
                );
              } else {
                tweenStyle = /** @type {DOMTarget} */
                tweenTarget.style;
                if (tweenType === tweenTypes.TRANSFORM) {
                  if (tweenTarget !== tweenTargetTransforms) {
                    if (tweenTransformsNeedUpdate) {
                      tweenTargetTransformsStyle.transform = buildTransformString(tweenTargetTransformsProperties);
                      tweenTransformsNeedUpdate = 0;
                    }
                    tweenTargetTransforms = tweenTarget;
                    tweenTargetTransformsStyle = tweenStyle;
                    tweenTargetTransformsProperties = tweenTarget[transformsSymbol];
                  }
                  tweenTargetTransformsProperties[tweenProperty] = value;
                  tweenTransformsNeedUpdate = 1;
                } else if (tweenType === tweenTypes.CSS) {
                  tweenStyle[tweenProperty] = value;
                } else if (tweenType === tweenTypes.CSS_VAR) {
                  tweenStyle.setProperty(
                    tweenProperty,
                    /** @type {String} */
                    value
                  );
                }
              }
              hasRendered = 1;
            } else {
              tween._value = value;
            }
          }
        }
        if (tweenTransformsNeedUpdate) tweenTargetTransformsStyle.transform = buildTransformString(tweenTargetTransformsProperties);
      }
      if (!isPrevOrCurrentTimeAboveZero) hasRendered = 0;
      if (!muteCallbacks && hasRendered && /** @type {JSAnimation} */
      tickable.onRender !== noop) {
        tickable.onRender(
          /** @type {JSAnimation} */
          tickable
        );
      }
    }
    if (!muteCallbacks && isPrevOrCurrentTimeAboveZero && tickable.onUpdate !== noop) {
      tickable.onUpdate(tickable);
    }
  } else if (tickMode === tickModes.NONE) {
    tickable._skippedTime = isCurrentTimeAboveZero ? tickable._skippedTime + tickableCurrentTime - tickablePrevTime : 0;
  }
  if (parent && isSetter) {
    if (
      // (tickableAbsoluteTime > 0 instead) of (tickableAbsoluteTime >= duration) to prevent floating point precision issues
      // see: https://github.com/juliangarnier/anime/issues/1088
      parent.began && completed === isRunningBackwards && (isRunningBackwards ? tickableAbsoluteTime <= minValue : tickableAbsoluteTime > 0)
    ) {
      if (!muteCallbacks) tickable.onComplete(tickable);
      tickable.completed = !isRunningBackwards;
    }
  } else if (isCurrentTimeAboveZero && isCurrentTimeEqualOrAboveDuration) {
    if (iterationCount === Infinity) {
      tickable._startTime += tickable._duration;
    } else if (tickable._currentIteration >= iterationCount - 1) {
      tickable.paused = true;
      if (!completed && !_hasChildren) {
        tickable.completed = true;
        if (!muteCallbacks && !(parent && (isRunningBackwards || !parent.began))) {
          tickable.onComplete(tickable);
          tickable._resolve(tickable);
        }
      }
    }
  } else {
    tickable.completed = false;
  }
  return hasRendered;
};
var tick = (tickable, time, muteCallbacks, internalRender, tickMode) => {
  const previousIteration = tickable._currentIteration;
  render(tickable, time, muteCallbacks, internalRender, tickMode);
  if (tickable._hasChildren) tickable.renderChildren(time, muteCallbacks, internalRender, tickMode, previousIteration);
};
var composeTweenValue = (tween, progress) => {
  const modifier = tween._modifier;
  const valueType = tween._valueType;
  const isNumber = valueType === valueTypes.NUMBER;
  const precision = isNumber && tween._tweenType === tweenTypes.OBJECT || progress === 0 || progress === 1 ? -1 : globals.precision;
  if (valueType === valueTypes.COMPLEX) return tween._value = composeComplexValue(tween, progress, precision);
  if (valueType === valueTypes.COLOR) {
    const fromNumbers = tween._fromNumbers;
    const toNumbers = tween._toNumbers;
    const channel = (i) => round(
      /** @type {Number} */
      modifier(Math.sqrt(fromNumbers[i] * fromNumbers[i] * (1 - progress) + toNumbers[i] * toNumbers[i] * progress)),
      0
    );
    return tween._value = `rgba(${channel(0)},${channel(1)},${channel(2)},${modifier(lerp(fromNumbers[3], toNumbers[3], progress))})`;
  }
  const number = modifier(round(lerp(tween._fromNumber, tween._toNumber, progress), precision));
  return tween._value = isNumber ? number : `${number}${tween._unit}`;
};

// node_modules/animejs/dist/modules/core/targets.js
var proxyLookups = /* @__PURE__ */ new WeakMap();
var getReplaceLookups = (target) => {
  const lookups = target[replaceLookupsSymbol];
  if (lookups !== true && lookups[lookupsOwnerSymbol] === target) return lookups;
  let own = proxyLookups.get(target);
  if (!own) proxyLookups.set(target, own = /* @__PURE__ */ Object.create(null));
  return own;
};
var dedupeSetThreshold = 128;
function getNodeList(v) {
  const n = isStr(v) ? scope.root.querySelectorAll(v) : v;
  if (n instanceof NodeList || n instanceof HTMLCollection) return n;
}
function parseTargets(targets) {
  if (isNil(targets)) return (
    /** @type {TargetsArray} */
    []
  );
  if (!isBrowser) return (
    /** @type {JSTargetsArray} */
    isArr(targets) && targets.flat(Infinity) || [targets]
  );
  if (isArr(targets)) {
    const flattened = (
      /** @type {TargetSelector[]} */
      targets.flat(Infinity)
    );
    const parsed = [];
    let seen = null;
    for (let i = 0, l = flattened.length; i < l; i++) {
      const item = flattened[i];
      const nodeList2 = getNodeList(item);
      for (let j = 0, jl = nodeList2 ? nodeList2.length : 1; j < jl; j++) {
        const target = (
          /** @type {Target} */
          nodeList2 ? nodeList2[j] : item
        );
        if (isNil(target) || (seen ? seen.has(target) : parsed.includes(target))) continue;
        parsed.push(target);
        if (seen) seen.add(target);
        else if (parsed.length > dedupeSetThreshold) seen = new Set(parsed);
      }
    }
    return parsed;
  }
  const nodeList = getNodeList(targets);
  if (nodeList) return (
    /** @type {DOMTargetsArray} */
    Array.from(nodeList)
  );
  return (
    /** @type {TargetsArray} */
    [targets]
  );
}
function registerTargets(targets) {
  const parsedTargetsArray = parseTargets(targets);
  for (let i = 0, l = parsedTargetsArray.length; i < l; i++) {
    const target = parsedTargetsArray[i];
    if (!target[replaceLookupsSymbol]) {
      const lookups = /* @__PURE__ */ Object.create(null);
      lookups[lookupsOwnerSymbol] = target;
      target[replaceLookupsSymbol] = lookups;
      if (target[replaceLookupsSymbol] !== lookups) {
        target[replaceLookupsSymbol] = true;
        proxyLookups.set(target, lookups);
      }
      const isSvgType = isSvg(target);
      const isDom = (
        /** @type {DOMTarget} */
        target.nodeType || isSvgType
      );
      if (isDom) {
        target[isDomSymbol] = true;
        target[isSvgSymbol] = isSvgType;
        target[transformsSymbol] = {};
      }
    }
  }
  return parsedTargetsArray;
}

// node_modules/animejs/dist/modules/core/styles.js
var propertyNamesCache = {};
var sanitizePropertyName = (propertyName, target, tweenType) => {
  if (tweenType === tweenTypes.TRANSFORM) {
    const t = shortTransforms.get(propertyName);
    return t ? t : propertyName;
  } else if (tweenType === tweenTypes.CSS || // Handle special cases where properties like "strokeDashoffset" needs to be set as "stroke-dashoffset"
  // but properties like "baseFrequency" should stay in lowerCamelCase
  tweenType === tweenTypes.ATTRIBUTE && (isSvg(target) && propertyName in /** @type {DOMTarget} */
  target.style)) {
    return propertyNamesCache[propertyName] || (propertyNamesCache[propertyName] = toLowerCase(propertyName));
  } else {
    return propertyName;
  }
};
var revertValues = (renderable, inlineStylesOnly = false) => {
  if (renderable._hasChildren) {
    forEachChildren(renderable, (child) => revertValues(child, inlineStylesOnly), true);
  } else {
    const animation = (
      /** @type {JSAnimation} */
      renderable
    );
    animation.pause();
    let previousTween = null;
    forEachChildren(animation, (tween) => {
      if (tween._composition === compositionTypes.muted) return;
      const tweenProperty = tween.property;
      const tweenTarget = tween.target;
      const restoresProperty = !previousTween || tweenTarget !== previousTween.target || tweenProperty !== previousTween.property;
      previousTween = tween;
      if (restoresProperty) {
        const tweenType = tween._tweenType;
        const originalInlinedValue = tween._inlineValue;
        const tweenHadNoInlineValue = originalInlinedValue === noOriginalValueSymbol || isNil(originalInlinedValue) || originalInlinedValue === emptyString;
        if (tween._setter) {
          if (!inlineStylesOnly && !tweenHadNoInlineValue) {
            const { d, n } = decomposeRawValue(originalInlinedValue);
            if (d) {
              const numbers = tween._numbers;
              for (let i = 0, l = d.length; i < l; i++) numbers[i] = d[i];
            } else {
              tween._number = n;
            }
            tween._setter(tweenTarget, tween._number, tween, 1);
          }
        } else if (tweenType === tweenTypes.OBJECT) {
          if (!inlineStylesOnly && originalInlinedValue !== noOriginalValueSymbol) {
            tweenTarget[tweenProperty] = originalInlinedValue;
          }
        } else if (tweenTarget[isDomSymbol]) {
          if (tweenType === tweenTypes.ATTRIBUTE) {
            if (!inlineStylesOnly) {
              if (tweenHadNoInlineValue) {
                tweenTarget.removeAttribute(tweenProperty);
              } else {
                tweenTarget.setAttribute(
                  tweenProperty,
                  /** @type {String} */
                  originalInlinedValue
                );
              }
            }
          } else {
            const targetStyle = (
              /** @type {DOMTarget} */
              tweenTarget.style
            );
            if (tweenType === tweenTypes.TRANSFORM) {
              const cachedTransforms = tweenTarget[transformsSymbol];
              if (tweenHadNoInlineValue) {
                delete cachedTransforms[tweenProperty];
              } else {
                cachedTransforms[tweenProperty] = originalInlinedValue;
              }
              if (!Object.keys(cachedTransforms).length) {
                targetStyle.removeProperty("transform");
              } else {
                targetStyle.transform = buildTransformString(cachedTransforms);
              }
            } else {
              if (tweenHadNoInlineValue) {
                targetStyle.removeProperty(toLowerCase(tweenProperty));
              } else {
                targetStyle[tweenProperty] = originalInlinedValue;
              }
            }
          }
        }
      }
      if (tweenTarget[isDomSymbol] && animation._tail === tween) {
        animation.targets.forEach((t) => {
          if (t.getAttribute && t.getAttribute("style") === emptyString) {
            t.removeAttribute("style");
          }
        });
      }
    });
  }
  return renderable;
};

// node_modules/animejs/dist/modules/core/clock.js
var Clock = class {
  /** @param {Number} [initTime] */
  constructor(initTime = 0) {
    this._deltaTime = -0;
    this._deltaTime = 0;
    this._currentTime = initTime;
    this._lastTickTime = initTime;
    this._startTime = initTime;
    this._skippedTime = -0;
    this._skippedTime = 0;
    this._fps = maxFps;
    this._speed = 1;
    this._hasChildren = false;
    this._head = null;
    this._tail = null;
  }
  get deltaTime() {
    return fromMs(this._deltaTime);
  }
  get fps() {
    return this._fps;
  }
  set fps(frameRate) {
    const fr = +frameRate;
    const fps = fr < minValue ? minValue : fr;
    if (fps > defaults.frameRate) defaults.frameRate = fps;
    this._fps = fps;
  }
  get speed() {
    return this._speed;
  }
  set speed(playbackRate) {
    const pbr = +playbackRate;
    this._speed = pbr < minValue ? minValue : pbr;
  }
  /**
   * @param  {Number} time
   * @param  {Number} [period] The time since the previous frame of the display
   * @return {tickModes}
   */
  requestTick(time, period = K / this._fps) {
    const frameDuration = K / this._fps;
    const elapsed = time - this._lastTickTime;
    const tolerance = (period < frameDuration ? period : frameDuration) * 0.5;
    if (elapsed + tolerance < frameDuration) return tickModes.NONE;
    const lead = clamp(frameDuration - elapsed, 0, frameDuration * 0.01);
    const isNearSlot = elapsed < frameDuration + tolerance * 1.5;
    this._lastTickTime = isNearSlot ? this._lastTickTime + frameDuration - lead : time;
    return tickModes.AUTO;
  }
};

// node_modules/animejs/dist/modules/animation/additive.js
var additiveLookups = /* @__PURE__ */ new Map();
var additive = {
  animation: null,
  update: noop
};
var updateAdditive = () => {
  const animation = additive.animation;
  for (let lookupTween = animation._head; lookupTween; lookupTween = lookupTween._next) {
    const valueType = lookupTween._valueType;
    const additiveValues = valueType === valueTypes.COMPLEX || valueType === valueTypes.COLOR ? lookupTween._toNumbers : null;
    if (additiveValues) {
      const fromNumbers = lookupTween._fromNumbers;
      for (let i = 0, l = additiveValues.length; i < l; i++) additiveValues[i] = fromNumbers[i];
    }
    let additiveValue = lookupTween._fromNumber;
    for (let tween = lookupTween._prevSibling; tween; tween = tween._prevSibling) {
      if (additiveValues) {
        for (let i = 0, l = tween._numbers.length; i < l; i++) additiveValues[i] += tween._numbers[i];
      } else {
        additiveValue += tween._number;
      }
    }
    lookupTween._toNumber = additiveValue;
  }
  render(animation, 1, 1, 0, tickModes.FORCE);
};
var addAdditiveTween = (tween) => {
  let properties = additiveLookups.get(tween.target);
  if (!properties) {
    properties = {};
    additiveLookups.set(tween.target, properties);
  }
  if (!additive.animation) additive.animation = {
    _duration: minValue,
    _offset: 0,
    _delay: 0,
    _head: null,
    _tail: null,
    // Blend tweens need the general loop and a progress per tween, so both render shortcuts stay off.
    _hasSharedProgress: false,
    _hasSimpleTweens: false
  };
  const animation = additive.animation;
  let lookupTween = properties[tween.property];
  if (!lookupTween) {
    lookupTween = { ...tween };
    lookupTween._composition = compositionTypes.replace;
    lookupTween._updateDuration = minValue;
    lookupTween._startTime = 0;
    lookupTween._numbers = cloneArray(tween._fromNumbers);
    lookupTween._number = 0;
    lookupTween._next = null;
    lookupTween._prev = null;
    properties[tween.property] = lookupTween;
    addChild(animation, lookupTween);
  }
  const toNumber = tween._toNumber;
  tween._fromNumber = lookupTween._fromNumber - toNumber;
  tween._toNumber = 0;
  tween._numbers = cloneArray(tween._fromNumbers);
  tween._number = 0;
  lookupTween._fromNumber = toNumber;
  if (tween._toNumbers.length) {
    const toNumbers = cloneArray(tween._toNumbers);
    toNumbers.forEach((value, i) => {
      tween._fromNumbers[i] = lookupTween._fromNumbers[i] - value;
      tween._toNumbers[i] = 0;
    });
    lookupTween._fromNumbers = toNumbers;
    lookupTween._toNumbers = cloneArray(toNumbers);
  }
  tween._prevSibling = lookupTween._prevSibling;
  lookupTween._prevSibling = tween;
  additive.update = updateAdditive;
};
var removeAdditiveTween = (tween) => {
  const properties = additiveLookups.get(tween.target);
  const lookupTween = properties && properties[tween.property];
  let linkingTween = lookupTween;
  while (linkingTween && linkingTween._prevSibling !== tween) linkingTween = linkingTween._prevSibling;
  if (!linkingTween) return;
  linkingTween._prevSibling = tween._prevSibling;
  tween._prevSibling = null;
  if (!lookupTween._prevSibling) {
    removeChild(additive.animation, lookupTween);
    delete properties[tween.property];
    if (!Object.keys(properties).length) additiveLookups.delete(tween.target);
    if (!additive.animation._head) additive.update = noop;
  }
};

// node_modules/animejs/dist/modules/engine/engine.js
var engineTickMethod = /* @__PURE__ */ (() => isBrowser ? requestAnimationFrame : setTimeout)();
var engineCancelMethod = /* @__PURE__ */ (() => isBrowser ? cancelAnimationFrame : clearTimeout)();
var Engine = class extends Clock {
  /** @param {Number} [initTime] */
  constructor(initTime) {
    super(initTime);
    this.useDefaultMainLoop = true;
    this.pauseOnDocumentHidden = true;
    this.defaults = defaults;
    this.paused = false;
    this.reqId = 0;
    this._lastTime = initTime;
    this._lastStartTime = initTime;
    this._ticking = false;
  }
  /** @param {Number} [time] A timestamp of the performance.now() clock, like the one of requestAnimationFrame */
  update(time = now()) {
    const period = time - this._currentTime;
    this._currentTime = time;
    if (this.requestTick(time, period)) {
      if (time < this._lastStartTime) holdLateTimers(time);
      const engineDeltaTime = this._deltaTime = time - this._lastTime;
      this._lastTime = time;
      const engineFps = this._fps;
      this._ticking = true;
      let activeTickable = (
        /** @type {Tickable} */
        this._head
      );
      while (activeTickable) {
        const nextTickable = activeTickable._next;
        if (!activeTickable.paused) {
          tick(
            activeTickable,
            (time - activeTickable._startTime) * activeTickable._speed * this._speed,
            0,
            // !muteCallbacks
            0,
            // !internalRender
            activeTickable._fps < engineFps ? activeTickable.requestTick(time, engineDeltaTime) : tickModes.AUTO
          );
        } else {
          removeChild(this, activeTickable);
          this._hasChildren = !!this._tail;
          activeTickable._running = false;
          if (activeTickable.completed && !activeTickable._cancelled) {
            activeTickable.cancel();
          }
        }
        activeTickable = nextTickable;
      }
      additive.update();
      this._ticking = false;
    }
  }
  wake() {
    if (this.useDefaultMainLoop && !this.reqId && !this.paused) {
      this.requestTick(this._currentTime = now());
      this.reqId = engineTickMethod(wakeEngine);
    }
    return this;
  }
  pause() {
    this.paused = true;
    engineCancelMethod(
      /** @type {NodeJS.Timeout & Number} */
      this.reqId
    );
    this.reqId = 0;
    return this;
  }
  resume() {
    this.paused = false;
    forEachChildren(this, (child) => child.resetTime());
    return this.wake();
  }
  // Getter and setter for speed
  get speed() {
    return this._speed;
  }
  set speed(playbackRate) {
    const speed = +playbackRate || minValue;
    const previousSpeed = this._speed;
    if (previousSpeed === speed) return;
    this._speed = speed;
    forEachChildren(this, (child) => child._startTime += child._currentTime * (1 / previousSpeed - 1 / speed) / child._speed);
  }
  // Getter and setter for timeUnit
  get timeUnit() {
    return globals.timeScale === 1 ? "ms" : "s";
  }
  set timeUnit(unit) {
    const timeScale = unit === "s" ? K : 1;
    if (globals.timeScale !== timeScale) {
      this.defaults.duration *= globals.timeScale / timeScale;
      globals.timeScale = timeScale;
    }
  }
  // Getter and setter for precision
  get precision() {
    return globals.precision;
  }
  set precision(precision) {
    globals.precision = precision;
  }
};
var engine = /* @__PURE__ */ (() => {
  const engine2 = new Engine(now());
  if (isBrowser) {
    globalVersions.engine = engine2;
    doc.addEventListener("visibilitychange", () => {
      if (!engine2.pauseOnDocumentHidden) return;
      doc.hidden ? engine2.pause() : engine2.resume();
    });
  }
  return engine2;
})();
var holdLateTimers = (time) => {
  for (let child = (
    /** @type {Tickable} */
    engine._head
  ); child; child = /** @type {Tickable} */
  child._next) {
    const timeToLastRender = child._currentTime / (child._speed * engine._speed);
    if (time < child._startTime + timeToLastRender) child._startTime = time - timeToLastRender;
  }
};
var tickEngine = (timestamp) => {
  if (engine._head) {
    engine.reqId = engineTickMethod(tickEngine, K / engine._fps);
    engine.update(timestamp);
  } else {
    engine.reqId = 0;
  }
};
var wakeEngine = (time = now()) => {
  if (time < engine._currentTime) time = engine._currentTime;
  engine._lastTickTime = -Infinity;
  engine._lastTime = time - engine._deltaTime;
  tickEngine(time);
};

// node_modules/animejs/dist/modules/animation/composition.js
var getFirstKeyframe = (tween) => {
  let firstKeyframe = tween;
  for (let keyframe = tween._prev; keyframe && keyframe.target === tween.target && keyframe.property === tween.property; keyframe = keyframe._prev) {
    if (keyframe._composition !== compositionTypes.muted) firstKeyframe = keyframe;
  }
  return firstKeyframe;
};
var overrideTween = (tween) => {
  tween = getFirstKeyframe(tween);
  for (let keyframe = tween; keyframe && keyframe.target === tween.target && keyframe.property === tween.property; keyframe = keyframe._next) {
    keyframe._isOverridden = overrideTypes.PERMANENT;
    keyframe._changeDuration = keyframe._currentTime = minValue;
  }
  tween.parent._hasSimpleTweens = false;
  const timeline = (
    /** @type {Timeline} */
    tween.parent.parent
  );
  if (timeline) timeline.removeTakeover(tween);
};
var getPreviousSibling = (target, property, animation, tweenStartTime) => {
  const lookups = getReplaceLookups(target);
  const sibling = lookups[property];
  const timeline = animation.parent;
  if (!sibling || !timeline || sibling.parent.parent !== timeline) return sibling;
  return lookups[property] = /** @type {Timeline} */
  timeline.getSiblingAtCut(sibling, animation, tweenStartTime);
};
var hasRenderingTweens = (renderable) => {
  let child = renderable._tail;
  while (child) {
    if (renderable._hasChildren) {
      if (hasRenderingTweens(
        /** @type {Renderable} */
        child
      )) return true;
    } else if (
      /** @type {Tween} */
      child._isOverridden !== overrideTypes.PERMANENT
    ) {
      return true;
    }
    child = child._prev;
  }
  return false;
};
var composeTween = (tween, tweenStartTime = tween._startTime) => {
  const tweenCompositionType = tween._composition;
  if (tweenCompositionType === compositionTypes.replace) {
    const lookups = getReplaceLookups(tween.target);
    const prevSibling = lookups[tween.property];
    const animation = tween.parent;
    lookups[tween.property] = tween;
    if (prevSibling) {
      const prevAnimation = prevSibling.parent;
      const timeline = (
        /** @type {Timeline} */
        animation.parent
      );
      if (prevAnimation === animation) {
        tween._isOverridden = prevSibling._isOverridden;
      } else if (timeline && timeline === prevAnimation.parent) {
        timeline.addTakeover(tween, prevSibling, tweenStartTime);
      } else {
        const previous = prevAnimation.parent || prevAnimation;
        const previousEndTime = previous._offset + (previous._delay + previous._duration) / previous._speed;
        if (round(previousEndTime - (timeline || animation)._offset, 7) > 0) {
          overrideTween(prevSibling);
          if (!hasRenderingTweens(previous)) previous.cancel();
        }
      }
    }
  } else if (tweenCompositionType === compositionTypes.blend) {
    addAdditiveTween(tween);
  }
};
var removeTweenSiblings = (tween) => {
  const tweenComposition = tween._composition;
  if (tweenComposition === compositionTypes.replace) {
    const tweenProperty = tween.property;
    const replaceTargetProps = getReplaceLookups(tween.target);
    if (replaceTargetProps[tweenProperty] === tween) replaceTargetProps[tweenProperty] = null;
  } else if (tweenComposition === compositionTypes.blend) {
    removeAdditiveTween(tween);
  }
};
var removeTargetsFromJSAnimation = (targetsSet, animation, propertyName) => {
  let tweensMatchesTargets = false;
  forEachChildren(animation, (tween) => {
    const tweenTarget = tween.target;
    if (targetsSet.has(tweenTarget)) {
      const tweenName = tween.property;
      const tweenType = tween._tweenType;
      if (!propertyName || sanitizePropertyName(propertyName, tweenTarget, tweenType) === tweenName) {
        removeChild(animation, tween);
        removeTweenSiblings(tween);
        tweensMatchesTargets = true;
      }
    }
  }, true);
  return tweensMatchesTargets;
};
var removeTargetsFromRenderable = (targets, renderable, propertyName) => {
  const targetsSet = targets instanceof Set ? targets : new Set(targets);
  const parent = (
    /** @type {Renderable|typeof engine} **/
    renderable ? renderable : engine
  );
  let removeMatches;
  if (parent._hasChildren) {
    let duration = 0, hasRemoved = false;
    forEachChildren(parent, (child) => {
      if (!child._hasChildren) {
        removeMatches = removeTargetsFromJSAnimation(
          targetsSet,
          /** @type {JSAnimation} */
          child,
          propertyName
        );
        if (removeMatches) hasRemoved = true;
        if (removeMatches && !child._head) {
          child.cancel();
          removeChild(parent, child);
          return;
        }
      } else if (child._head) {
        removeTargetsFromRenderable(targetsSet, child, propertyName);
      } else {
        child._hasChildren = false;
      }
      const end = child._offset + child._delay + child._duration;
      if (end > duration) duration = end;
    }, true);
    if (!isUnd(
      /** @type {Renderable} */
      parent._iterationDuration
    )) {
      const timeline = (
        /** @type {Timeline} */
        parent
      );
      hasRemoved ? timeline.updateDurationAndTakeovers(duration) : timeline.updateDuration(duration);
    }
  } else {
    removeMatches = removeTargetsFromJSAnimation(
      targetsSet,
      /** @type {JSAnimation} */
      parent,
      propertyName
    );
    if (removeMatches && /** @type {Renderable} */
    parent.parent) parent.parent.updateDurationAndTakeovers();
  }
  if (removeMatches && !parent._head) {
    parent._hasChildren = false;
    if (
      /** @type {Renderable} */
      parent.cancel
    ) parent.cancel();
  }
};

// node_modules/animejs/dist/modules/timer/timer.js
var resetTimerProperties = (timer, softReset, isPastEnd = false) => {
  if (softReset) timer._currentTime = min(timer._currentTime, timer._duration);
  if (isPastEnd) timer._currentTime = timer._duration;
  timer.paused = true;
  timer.began = timer.completed = isPastEnd;
  timer._deltaTime = 0;
};
var reviveTimer = (timer) => {
  if (!timer._cancelled) return;
  if (timer._hasChildren) {
    forEachChildren(timer, reviveTimer);
    timer.rebuildTakeovers();
  } else {
    forEachChildren(timer, (tween) => {
      if (tween._composition !== compositionTypes.blend || tween._currentTime > 0 && tween._currentTime < tween._changeDuration) tween._currentTime = NaN;
      if (tween._composition === compositionTypes.blend) {
        composeTween(tween);
      } else if (tween._composition === compositionTypes.replace && !timer.parent) {
        tween._isOverridden = overrideTypes.NONE;
        tween._changeDuration = tween._updateDuration;
        composeTween(tween);
      }
    });
  }
  timer._cancelled = 0;
};
var seekTimer = (timer, time, muteCallbacks, internalRender) => {
  reviveTimer(timer);
  if (time < timer._duration) timer.completed = false;
  const isPaused = timer.paused;
  timer.paused = true;
  if (timer.parent && !internalRender) timer.parent.updateTakeovers(timer._offset + (time + timer._delay) / timer._speed);
  tick(timer, time, ~~muteCallbacks, ~~internalRender, tickModes.AUTO);
  return isPaused ? timer : timer.resume();
};
var stretchTimer = (timer, duration) => {
  const currentDuration = timer._duration;
  const normalizedDuration = normalizeTime(duration);
  if (currentDuration === normalizedDuration) return;
  const timeScale = duration / currentDuration;
  const count = timer.iterationCount;
  timer._duration = normalizedDuration;
  timer._startTime -= timer._currentTime * (timeScale - 1) / (timer._speed * engine._speed);
  timer._currentTime = timer._currentTime / currentDuration * normalizedDuration;
  timer._delay = roundTime(timer._delay * timeScale);
  timer._loopDelay = roundTime(timer._loopDelay * timeScale);
  timer._iterationDuration = count === 1 ? normalizedDuration : normalizeTime(count > 1 && count < Infinity ? (normalizedDuration + timer._loopDelay) / count - timer._loopDelay : timer._iterationDuration * timeScale);
  return timeScale;
};
var timerId = 0;
var sortByPriority = (prev, child) => prev._priority > child._priority;
var Timer = class extends Clock {
  /**
   * @param {TimerParams} [parameters]
   * @param {Timeline} [parent]
   * @param {Number} [parentPosition]
   */
  constructor(parameters = {}, parent = null, parentPosition = 0) {
    super(-0);
    this._currentTime = 0;
    ++timerId;
    const {
      id,
      delay,
      duration,
      reversed,
      alternate,
      loop,
      loopDelay,
      autoplay,
      muted,
      frameRate,
      playbackRate,
      priority,
      onComplete,
      onLoop,
      onPause,
      onBegin,
      onBeforeUpdate,
      onUpdate
    } = parameters;
    if (scope.current) scope.current.register(this);
    const timerInitTime = parent ? 0 : engine._lastTickTime;
    const timerDefaults = parent ? parent.defaults : globals.defaults;
    const timerDelay = toMs(
      /** @type {Number} */
      isFnc(delay) || isUnd(delay) ? timerDefaults.delay : +delay
    );
    const timerDuration = isFnc(duration) || isUnd(duration) ? Infinity : toMs(+duration);
    const timerLoop = setValue(loop, timerDefaults.loop);
    const timerLoopDelay = toMs(setValue(loopDelay, timerDefaults.loopDelay));
    let timerIterationCount = timerLoop === true || timerLoop === Infinity || /** @type {Number} */
    timerLoop < 0 ? Infinity : (
      /** @type {Number} */
      timerLoop + 1
    );
    if (!parent && engine.useDefaultMainLoop && !engine.reqId) engine.requestTick(now());
    this.id = !isUnd(id) ? id : timerId;
    this.parent = parent;
    this._duration = getTotalDuration(timerDuration, timerLoopDelay, timerIterationCount);
    this.backwards = false;
    this.paused = true;
    this.muted = !!(parent && parent.muted) || !!setValue(muted, timerDefaults.muted);
    this.began = false;
    this.completed = false;
    this.onBegin = onBegin || timerDefaults.onBegin;
    this.onBeforeUpdate = onBeforeUpdate || timerDefaults.onBeforeUpdate;
    this.onUpdate = onUpdate || timerDefaults.onUpdate;
    this.onLoop = onLoop || timerDefaults.onLoop;
    this.onPause = onPause || timerDefaults.onPause;
    this.onComplete = onComplete || timerDefaults.onComplete;
    if (this.muted) this.onBegin = this.onBeforeUpdate = this.onUpdate = this.onLoop = this.onPause = this.onComplete = noop;
    this._iterationDuration = timerDuration;
    this.iterationCount = timerIterationCount;
    this._autoplay = parent ? false : setValue(autoplay, timerDefaults.autoplay);
    this._offset = parent ? parentPosition : engine._lastTickTime - engine._startTime;
    this._delay = timerDelay;
    this._loopDelay = timerLoopDelay;
    this._iterationTime = -0;
    this._iterationTime = 0;
    this._currentIteration = 0;
    this._resolve = noop;
    this._running = false;
    this._reversed = +setValue(reversed, timerDefaults.reversed);
    this._reverse = this._reversed;
    this._cancelled = 0;
    this._alternate = setValue(alternate, timerDefaults.alternate);
    this._prev = null;
    this._next = null;
    this._lastTickTime = timerInitTime;
    this._startTime = timerInitTime;
    this._fps = setValue(frameRate, timerDefaults.frameRate);
    this._speed = setValue(playbackRate, timerDefaults.playbackRate);
    this._priority = +setValue(priority, 1);
  }
  get cancelled() {
    return !!this._cancelled;
  }
  set cancelled(cancelled) {
    cancelled ? this.cancel() : this.reset(true).play();
  }
  get duration() {
    return fromMs(this._duration);
  }
  get iterationDuration() {
    return fromMs(this._iterationDuration);
  }
  get currentTime() {
    return fromMs(clamp(round(this._currentTime, 0), min(-this._delay, 0), this._duration));
  }
  set currentTime(time) {
    this.seek(+time);
  }
  get iterationCurrentTime() {
    return fromMs(clamp(round(this._iterationTime, 0), 0, this._iterationDuration));
  }
  set iterationCurrentTime(time) {
    this.currentTime = fromMs((this._iterationDuration + this._loopDelay) * this._currentIteration) + time;
  }
  get progress() {
    return clamp(round(this._currentTime / this._duration, 10), 0, 1);
  }
  set progress(progress) {
    this.currentTime = this.duration * progress;
  }
  get iterationProgress() {
    return clamp(round(this._iterationTime / this._iterationDuration, 10), 0, 1);
  }
  set iterationProgress(progress) {
    this.iterationCurrentTime = this.iterationDuration * progress;
  }
  get currentIteration() {
    return this._currentIteration;
  }
  set currentIteration(iterationCount) {
    this.currentTime = fromMs((this._iterationDuration + this._loopDelay) * clamp(+iterationCount, 0, this.iterationCount - 1));
  }
  get reversed() {
    return !!this._reversed;
  }
  set reversed(reverse) {
    reverse ? this.reverse() : this.play();
  }
  get speed() {
    return super.speed;
  }
  set speed(playbackRate) {
    const previousSpeed = this._speed;
    super.speed = playbackRate;
    if (this._running) this._startTime += this._currentTime * (1 / previousSpeed - 1 / this._speed) / engine._speed;
  }
  /**
   * @param  {Boolean} [softReset]
   * @return {this}
   */
  reset(softReset = false) {
    reviveTimer(this);
    if (this._reversed && !this._reverse) this.reversed = false;
    tick(this, 0 - this._delay, 1, ~~softReset, tickModes.FORCE);
    resetTimerProperties(this, softReset);
    return this;
  }
  /**
   * @param  {Boolean} internalRender
   * @return {this}
   */
  init(internalRender = false) {
    this.fps = this._fps;
    this.speed = this._speed;
    if (!internalRender && this._hasChildren) {
      tick(this, this._duration - this._delay, 1, ~~internalRender, tickModes.FORCE);
    }
    this.reset(internalRender);
    const autoplay = this._autoplay;
    if (autoplay === true) {
      this.resume();
    } else if (autoplay && !isUnd(
      /** @type {ScrollObserver} */
      autoplay.linked
    )) {
      autoplay.link(this);
    }
    return this;
  }
  /** @return {this} */
  resetTime() {
    const timeScale = 1 / (this._speed * engine._speed);
    this._startTime = now() - this._currentTime * timeScale;
    return this;
  }
  /** @return {this} */
  pause() {
    if (this.paused) return this;
    this.paused = true;
    this.onPause(this);
    return this;
  }
  /** @return {this} */
  resume() {
    if (!this.paused) return this;
    reviveTimer(this);
    this.paused = false;
    if (this._duration <= minValue && this._delay <= 0 && !this._hasChildren) {
      tick(this, minValue - this._delay, 0, 0, tickModes.FORCE);
    } else {
      if (!this._running) {
        addChild(engine, this, sortByPriority);
        engine._hasChildren = true;
        this._running = true;
      }
      this.resetTime();
      this._startTime -= 12;
      engine._lastStartTime = this._startTime + this._currentTime / (this._speed * engine._speed);
      engine.wake();
    }
    return this;
  }
  /** @return {this} */
  restart() {
    return this.reset().resume();
  }
  /**
   * @param  {Number} time
   * @param  {Boolean|Number} [muteCallbacks]
   * @param  {Boolean|Number} [internalRender]
   * @return {this}
   */
  seek(time, muteCallbacks = 0, internalRender = 0) {
    return seekTimer(this, toMs(time), muteCallbacks, internalRender);
  }
  /** @return {this} */
  alternate() {
    const reversed = this._reversed;
    const count = this.iterationCount;
    const duration = this._iterationDuration;
    const timeScale = 1 / (this._speed * engine._speed);
    const lastRenderTime = this._startTime + this._currentTime * timeScale;
    const iterations = count === Infinity ? floor(maxValue / duration) : count;
    this._reversed = +(this._alternate && !(iterations % 2) ? reversed : !reversed);
    if (count === Infinity) {
      this.iterationProgress = this._reversed ? 1 - this.iterationProgress : this.iterationProgress;
    } else {
      this._currentIteration = count - 1 - this._currentIteration;
      seekTimer(this, this._duration - min(this._currentTime, this._duration), 0, 0);
    }
    this._startTime = lastRenderTime - this._currentTime * timeScale;
    return this;
  }
  /** @return {this} */
  play() {
    if (this._reversed) this.alternate();
    return this.resume();
  }
  /** @return {this} */
  reverse() {
    if (!this._reversed) this.alternate();
    return this.resume();
  }
  // TODO: Move all the animation / tweens / children related code to Animation / Timeline
  /** @return {this} */
  cancel() {
    if (this._cancelled) return this.pause();
    if (this._hasChildren) {
      forEachChildren(this, (child) => child.cancel(), true);
    } else {
      forEachChildren(this, removeTweenSiblings);
    }
    this._cancelled = 1;
    return this.pause();
  }
  /**
   * @param  {Number} newDuration
   * @return {this}
   */
  stretch(newDuration) {
    if (!isUnd(stretchTimer(this, normalizeTime(toMs(newDuration)))) && this.parent) this.parent.updateDurationAndTakeovers();
    return this;
  }
  /**
    * Cancels the timer by seeking it back to 0 and reverting the attached scroller if necessary
    * @param {Boolean} [render] Pass false to skip the seek to 0 and leave the clock where it is
    * @return {this}
    */
  revert(render2 = true) {
    if (render2) tick(this, 0 - this._delay, 1, 0, tickModes.AUTO);
    const ap = (
      /** @type {ScrollObserver} */
      this._autoplay
    );
    if (ap && ap.linked === this) ap.revert();
    return this.cancel();
  }
  /**
    * Immediately completes the timer, cancels it and triggers the onComplete callback
    * @param  {Boolean|Number} [muteCallbacks]
    * @return {this}
    */
  complete(muteCallbacks = 0) {
    return seekTimer(this, this._duration, muteCallbacks, 0).cancel();
  }
  // Define then as a getter so getCompletionThen can hide it during resolution without a field on each Timer.
  /** @return {<T = Omit<this, 'then'>>(callback?: (this: void, self: Omit<this, 'then'>) => T) => Promise<Awaited<T>>} */
  get then() {
    return (
      /** @type {any} */
      getCompletionThen(this)
    );
  }
};

// node_modules/animejs/dist/modules/easings/none.js
var none = (t) => t;

// node_modules/animejs/dist/modules/easings/eases/parser.js
var easeInPower = (p) => (t) => pow(t, p);
var easeInExpo = (t) => (pow(2, 10 * t) - 1) / 1023;
var easeTypes = {
  in: (easeIn) => easeIn,
  out: (easeIn) => (t) => 1 - easeIn(1 - t),
  inOut: (easeIn) => (t) => t < 0.5 ? easeIn(t * 2) / 2 : 1 - easeIn(t * -2 + 2) / 2,
  outIn: (easeIn) => (t) => t < 0.5 ? (1 - easeIn(1 - t * 2)) / 2 : (easeIn(t * 2 - 1) + 1) / 2
};
var powerEaseTypes = {
  in: (easeIn) => easeIn,
  out: (easeIn) => (t) => 1 - easeIn(1 - t),
  inOut: (easeIn) => (t) => {
    const eased = easeIn(t < 0.5 ? t * 2 : t * -2 + 2);
    return t < 0.5 ? eased / 2 : 1 - eased / 2;
  },
  outIn: (easeIn) => (t) => {
    const eased = easeIn(t < 0.5 ? 1 - t * 2 : t * 2 - 1);
    return t < 0.5 ? (1 - eased) / 2 : (eased + 1) / 2;
  }
};
var powers = {
  Quad: 2,
  Cubic: 3,
  Quart: 4,
  Quint: 5
};
var halfPI = PI / 2;
var doublePI = PI * 2;
var easeInFunctions = {
  /** @type {EasingFunction} */
  Sine: (t) => 1 - cos(t * halfPI),
  /** @type {EasingFunction} */
  Circ: (t) => 1 - sqrt(1 - t * t),
  Expo: easeInExpo,
  /** @type {EasingFunction} */
  Bounce: (t) => {
    let pow2, b = 4;
    while (t < ((pow2 = pow(2, --b)) - 1) / 11 && b) ;
    return 1 / pow(4, 3 - b) - 7.5625 * pow((pow2 * 3 - 2) / 22 - t, 2);
  },
  /** @type {BackEasing} */
  Back: (overshoot = 1.7) => (t) => (+overshoot + 1) * t * t * t - +overshoot * t * t,
  /** @type {ElasticEasing} */
  Elastic: (amplitude = 1, period = 0.3) => {
    const a = clamp(+amplitude, 1, 10);
    const p = clamp(+period, minValue, 2);
    const s = p / doublePI * asin(1 / a);
    const e = doublePI / p;
    return (t) => -a * easeInExpo(t) * sin((1 - t - s) * e);
  }
};
var eases = /* @__PURE__ */ (() => {
  const list = { linear: none, none };
  for (let type in easeTypes) {
    const powerEaseType = powerEaseTypes[type];
    list[type] = makeTweakable("Ease", type, (p = 1.68) => powerEaseType(easeInPower(+p)));
    for (let name in powers) {
      list[type + name] = powerEaseType(easeInPower(powers[name]));
    }
    for (let name in easeInFunctions) {
      const easeIn = easeInFunctions[name];
      const easeType = easeTypes[type];
      list[type + name] = /** @type {EasingFunctionWithParams|EasingFunction} */
      name === "Back" || name === "Elastic" ? makeTweakable("Ease", type + name, (a, b) => easeType(
        /** @type {EasingFunctionWithParams} */
        easeIn(a, b)
      )) : easeType(
        /** @type {EasingFunction} */
        easeIn
      );
    }
  }
  return (
    /** @type {EasesFunctions} */
    list
  );
})();
var easesLookups = /* @__PURE__ */ Object.create(null);
var parseEaseString = (string) => {
  if (easesLookups[string]) return easesLookups[string];
  const split = string.slice(0, -1).split("(");
  const hasParams = split.length > 1;
  const name = hasParams ? split[0] : string;
  const ease = Object.hasOwn(eases, name) && eases[name];
  const isFactory = easeTypes[name] || name.includes("Back") || name.includes("Elastic");
  if (!ease || hasParams && !isFactory) return none;
  return easesLookups[string] = isFactory ? ease(...hasParams ? split[1].split(",") : []) : ease;
};
var parseEase = (ease) => isFnc(ease) ? ease : isStr(ease) ? parseEaseString(
  /** @type {String} */
  ease
) : none;

// node_modules/animejs/dist/modules/animation/animation.js
var inlineValueStore = /* @__PURE__ */ Object.create(null);
inlineValueStore.value = noOriginalValueSymbol;
var JSAnimationId = 0;
var getKeyframeDuration = (duration, index, length) => {
  const part = duration / length;
  return index < length - 1 ? part : duration - (length - 1) * fromMs(toMs(part));
};
var generateKeyframes = (keyframes, parameters) => {
  const properties = {};
  if (isArr(keyframes)) {
    const frames = (
      /** @type {DurationKeyframes} */
      keyframes
    );
    for (let i = 0, l = frames.length; i < l; i++) {
      const frame = frames[i];
      for (let name in frame) {
        if (isKey(name)) properties[name] = null;
      }
    }
    for (let propName in properties) {
      const propArray = frames.map((key) => {
        const newKey = {};
        for (let p in key) {
          const keyValue = (
            /** @type {TweenPropValue} */
            key[p]
          );
          if (isKey(p)) {
            if (p === propName) {
              newKey.to = keyValue;
            }
          } else {
            newKey[p] = keyValue;
          }
        }
        return newKey;
      });
      properties[propName] = /** @type {ArraySyntaxValue} */
      propArray;
    }
  } else {
    const totalDuration = (
      /** @type {Number} */
      setValue(parameters.duration, globals.defaults.duration)
    );
    const keys = Object.keys(keyframes).map((key) => {
      return { o: parseFloat(key) / 100, p: keyframes[key] };
    }).sort((a, b) => a.o - b.o);
    keys.forEach((key) => {
      const offset = key.o;
      const prop = key.p;
      for (let name in prop) {
        if (isKey(name)) {
          let propArray = (
            /** @type {Array} */
            properties[name]
          );
          if (!propArray) propArray = properties[name] = [];
          const duration = fromMs(toMs(offset * totalDuration));
          const length = propArray.length;
          const keyObj = { to: prop[name] };
          let durProgress = 0;
          for (let i = 0; i < length; i++) {
            durProgress += propArray[i].duration;
          }
          if (length === 1) {
            keyObj.from = propArray[0].to;
          }
          if (prop.ease) {
            keyObj.ease = prop.ease;
          }
          keyObj.duration = duration - durProgress;
          propArray.push(keyObj);
        }
      }
    });
    for (let name in properties) {
      const propArray = (
        /** @type {Array} */
        properties[name]
      );
      let prevEase;
      for (let i = 0, l = propArray.length; i < l; i++) {
        const prop = propArray[i];
        const currentEase = prop.ease;
        prop.ease = prevEase ? prevEase : void 0;
        prevEase = currentEase;
      }
      if (!propArray[0].duration) {
        propArray.shift();
      }
    }
  }
  return properties;
};
var initTweens = (animation, iterationDuration) => {
  const head = animation._head;
  let shared = !!(head && head._next && head._ease !== none);
  let simple = !!head;
  let previous = null;
  let tween = head;
  while (tween) {
    const duration = iterationDuration - tween._startTime;
    if (tween._changeDuration === tween._updateDuration && abs(duration - tween._updateDuration) <= minValue) tween._changeDuration = tween._updateDuration = duration;
    if (shared && (tween._ease !== head._ease || tween._startTime !== head._startTime || tween._updateDuration !== head._updateDuration)) shared = false;
    if (simple && (tween._valueType !== valueTypes.NUMBER || tween._tweenType !== tweenTypes.OBJECT || tween._composition === compositionTypes.blend || tween._isOverridden || previous && previous.target === tween.target && previous.property === tween.property)) simple = false;
    previous = tween;
    tween = tween._next;
  }
  animation._hasSharedProgress = shared;
  animation._hasSimpleTweens = simple;
};
var stretchAnimation = (animation, duration) => {
  const timeScale = stretchTimer(animation, duration);
  if (!isUnd(timeScale)) forEachChildren(animation, (tween) => {
    const startTime = roundTime(tween._startTime * timeScale);
    tween._updateDuration = roundTime((tween._startTime + tween._updateDuration) * timeScale) - startTime || minValue;
    tween._changeDuration = roundTime((tween._startTime + tween._changeDuration) * timeScale) - startTime || minValue;
    tween._currentTime *= timeScale;
    tween._startTime = startTime;
    tween._keyStart = roundTime(tween._keyStart * timeScale);
    tween._keyEnd = roundTime(tween._keyEnd * timeScale);
  });
  return timeScale;
};
var refreshTweens = (animation) => {
  forEachChildren(animation, (tween) => {
    const toFunc = tween._toFunc;
    const fromFunc = tween._fromFunc;
    const hasFromFunc = fromFunc && fromFunc !== noop && fromFunc !== toFunc;
    if (toFunc || hasFromFunc) {
      tween._currentTime = NaN;
      setFromValue(tween, hasFromFunc ? fromFunc() : getOriginalAnimatableValue(tween.target, tween.property, tween._tweenType));
      if (toFunc) {
        const computedToValue = toFunc();
        const toValue = isObj(computedToValue) && !isUnd(computedToValue.to) ? computedToValue.to : computedToValue;
        if (isArr(toValue)) {
          const { t, n: n2, u, o: o2, d: d2 } = decomposeRawValue(toValue[0]);
          let number = n2;
          if (u !== tween._unit && tween.target[isDomSymbol]) {
            number = convertValueUnit(
              /** @type {DOMTarget} */
              tween.target,
              n2,
              u,
              tween._unit,
              t,
              true
            );
          }
          tween._fromNumbers = cloneArray(d2);
          tween._fromNumber = o2 ? getRelativeValue(tween._fromNumber, number, o2) : number;
          decomposeRawValue(toValue[1]);
        } else {
          decomposeRawValue(toValue);
        }
        const { d, s, o, n } = decomposedOriginalValue;
        tween._toNumbers = cloneArray(d);
        tween._strings = cloneArray(s);
        tween._toNumber = o ? getRelativeValue(tween._fromNumber, n, o) : n;
        if (fromFunc === toFunc) {
          tween._fromNumber = tween._toNumber;
          tween._fromNumbers = cloneArray(tween._toNumbers);
        }
      }
    }
  });
  if (animation._duration === minValue && !(animation.parent && animation._currentTime < 0)) animation.reset(true).resume();
};
var JSAnimation = class extends Timer {
  /**
   * @param {TargetsParam} targets
   * @param {AnimationParams} parameters
   * @param {Timeline} [parent]
   * @param {Number} [parentPosition]
   * @param {Boolean} [fastSet=false]
   * @param {Number} [index=0]
   * @param {TargetsArray} [allTargets]
   */
  constructor(targets, parameters, parent, parentPosition, fastSet = false, index = 0, allTargets) {
    super(
      /** @type {TimerParams & AnimationParams} */
      parameters,
      parent,
      parentPosition
    );
    this._head;
    this._tail;
    this._hasSharedProgress = false;
    this._hasSimpleTweens = false;
    ++JSAnimationId;
    const parsedTargets = registerTargets(targets);
    const targetsLength = parsedTargets.length;
    const kfParams = (
      /** @type {AnimationParams} */
      parameters.keyframes
    );
    const params = (
      /** @type {AnimationParams} */
      kfParams ? mergeObjects(generateKeyframes(
        /** @type {DurationKeyframes} */
        kfParams,
        parameters
      ), parameters) : parameters
    );
    const {
      id,
      delay,
      duration,
      ease,
      playbackEase,
      modifier,
      composition,
      onRender
    } = params;
    const animDefaults = parent ? parent.defaults : globals.defaults;
    const animEase = setValue(ease, animDefaults.ease);
    const animPlaybackEase = setValue(playbackEase, animDefaults.playbackEase);
    const parsedAnimPlaybackEase = animPlaybackEase ? parseEase(animPlaybackEase) : null;
    this._ease = parsedAnimPlaybackEase;
    const hasSpring = !isUnd(
      /** @type {Spring} */
      animEase.ease
    );
    const tEasing = hasSpring ? (
      /** @type {Spring} */
      animEase.ease
    ) : setValue(ease, parsedAnimPlaybackEase ? "linear" : animDefaults.ease);
    const tDuration = hasSpring ? (
      /** @type {Spring} */
      animEase.settlingDuration
    ) : setValue(duration, animDefaults.duration);
    const tDelay = setValue(delay, animDefaults.delay);
    const tModifier = modifier || animDefaults.modifier;
    const tComposition = isUnd(composition) && targetsLength >= K ? compositionTypes.none : !isUnd(composition) ? composition : animDefaults.composition;
    if (hasSpring) animEase.parent = this;
    const animationMuted = this.muted;
    let iterationDuration = NaN;
    let iterationDelay = NaN;
    let shouldTriggerRender = 0;
    const tl = allTargets || parsedTargets;
    for (let targetIndex = 0; targetIndex < targetsLength; targetIndex++) {
      const target = parsedTargets[targetIndex];
      const ti = index || targetIndex;
      for (let p in params) {
        if (isKey(p)) {
          const tweenType = getTweenType(target, p);
          const adapterProp = resolveAdapterEntry(target, p);
          const propName = sanitizePropertyName(p, target, tweenType);
          const propValue = (
            /** @type {TweenPropValue} */
            params[p]
          );
          const isPropValueArray = isArr(propValue);
          let keyframes = null;
          let firstFromValue;
          let firstToValue;
          let hasFirstFrameValues = false;
          const isSetValue = fastSet && !isPropValueArray && !isObj(propValue);
          if (isSetValue) {
            firstFromValue = firstToValue = propValue;
            hasFirstFrameValues = true;
          }
          if (isPropValueArray) {
            const arrayLength = (
              /** @type {Array} */
              propValue.length
            );
            const isNotObjectValue = !isObj(propValue[0]);
            if (arrayLength > 2 && isNotObjectValue) {
              keyframes = [];
              propValue.forEach((v, i) => {
                if (!i) {
                  firstFromValue = v;
                } else if (i === 1) {
                  firstToValue = v;
                  hasFirstFrameValues = true;
                  keyframes.push(v);
                } else {
                  keyframes.push(v);
                }
              });
            } else if (arrayLength !== 2 || !isNotObjectValue) {
              keyframes = /** @type {Array.<TweenPropValue>} */
              propValue;
            }
          }
          let prevTween = null;
          let prevKeyTween = null;
          let lastTweenChangeEndTime = 0;
          let tweenIndex = 0;
          let firstTween = null;
          for (let l = keyframes ? keyframes.length : 1; tweenIndex < l; tweenIndex++) {
            const keyframe = keyframes ? keyframes[tweenIndex] : propValue;
            const isFirstFrameValues = !tweenIndex && hasFirstFrameValues;
            let key = !isFirstFrameValues && isObj(keyframe) ? (
              /** @type {TweenParamsOptions & TweenValues} */
              keyframe
            ) : null;
            const computedComposition = getFunctionValue(setValue(key?.composition, tComposition), target, ti, tl, null);
            let tweenComposition = isNum(computedComposition) ? computedComposition : compositionNames[computedComposition];
            const tweenMuted = animationMuted || !!key?.muted;
            if (tweenMuted) tweenComposition = compositionTypes.none;
            const tailTween = tweenComposition !== compositionTypes.none ? getReplaceLookups(target)[propName] : null;
            const prevSiblingTween = parent && tailTween && tailTween.parent.parent === parent ? tailTween : prevTween;
            const isSampled = prevSiblingTween && prevSiblingTween.parent !== this;
            let sampledTime = isSampled ? parent.sampleAtCut(prevSiblingTween, this, lastTweenChangeEndTime) : NaN;
            let tweenDelay = toMs(getFunctionValue(setValue(key?.delay, !tweenIndex ? tDelay : 0), target, ti, tl, prevSiblingTween));
            if (isSampled) sampledTime = parent.sampleAtCut(prevSiblingTween, this, lastTweenChangeEndTime + tweenDelay, sampledTime);
            const rawToValue = isFirstFrameValues ? firstToValue : key ? key.to : keyframe;
            let toFunc = isFirstFrameValues ? null : getValueResolver(rawToValue, target, ti, tl, prevSiblingTween);
            let computedToValue = toFunc ? toFunc() : rawToValue;
            let tweenToValue;
            if (!isFirstFrameValues && isObj(computedToValue) && !isUnd(computedToValue.to)) {
              tweenDelay = isUnd(computedToValue.delay) && isUnd(key?.delay) ? tweenDelay : toMs(getFunctionValue(setValue(computedToValue.delay, !tweenIndex ? tDelay : 0), target, ti, tl, prevSiblingTween));
              if (isSampled && parent.sampleAtCut(prevSiblingTween, this, lastTweenChangeEndTime + tweenDelay, sampledTime) !== sampledTime && toFunc) computedToValue = toFunc();
              key = computedToValue;
              tweenToValue = computedToValue.to;
            } else {
              tweenToValue = computedToValue;
            }
            const rawFromValue = key?.from;
            let fromFunc = getValueResolver(rawFromValue, target, ti, tl, prevSiblingTween);
            const tweenFromValue = fromFunc ? fromFunc() : rawFromValue;
            const easeToParse = key?.ease || tEasing;
            const easeFunctionResult = getFunctionValue(easeToParse, target, ti, tl, prevSiblingTween);
            const keyEasing = isFnc(easeFunctionResult) || isStr(easeFunctionResult) ? easeFunctionResult : easeToParse;
            const hasSpring2 = !isUnd(keyEasing) && !isUnd(
              /** @type {Spring} */
              keyEasing.ease
            );
            const tweenEasing = hasSpring2 ? (
              /** @type {Spring} */
              keyEasing.ease
            ) : keyEasing;
            const tweenDuration = hasSpring2 ? (
              /** @type {Spring} */
              keyEasing._settlingDuration
            ) : toMs(getFunctionValue(setValue(key?.duration, l > 1 ? getKeyframeDuration(getFunctionValue(tDuration, target, ti, tl, prevSiblingTween), tweenIndex, l) : tDuration), target, ti, tl, prevSiblingTween));
            const tweenModifier = key?.modifier || tModifier;
            const hasFromValue = !isUnd(tweenFromValue);
            const hasToValue = isFirstFrameValues || !isUnd(tweenToValue);
            const isFromToArray = isArr(tweenToValue);
            const isFromToValue = isFirstFrameValues || isFromToArray || hasFromValue && hasToValue;
            const tweenStartTime = tweenIndex ? lastTweenChangeEndTime + tweenDelay : tweenDelay;
            if (!shouldTriggerRender && !tweenMuted && (hasFromValue || isFromToArray || isFirstFrameValues)) shouldTriggerRender = 1;
            let prevSibling = prevTween;
            if (!prevTween && tweenComposition !== compositionTypes.none) prevSibling = getPreviousSibling(target, propName, this, tweenStartTime);
            let fromType, toType;
            let fromNumber, toNumber;
            let fromUnit, toUnit, fromOperator, toOperator;
            let fromNumbers, toNumbers;
            let fromStrings, toStrings;
            let inlineValue = noOriginalValueSymbol;
            if (isFromToValue) {
              const fromValue = isFirstFrameValues ? firstFromValue : isFromToArray ? tweenToValue[0] : tweenFromValue;
              const fromValueFunc = isFirstFrameValues || isFromToArray ? getValueResolver(fromValue, target, ti, tl, prevSiblingTween) : null;
              if (fromValueFunc) fromFunc = fromValueFunc;
              const resolvedFromValue = fromValueFunc ? fromValueFunc() : fromValue;
              ({ t: fromType, n: fromNumber, u: fromUnit, o: fromOperator, d: fromNumbers, s: fromStrings } = decomposeRawValue(resolvedFromValue));
              const toValue = isFirstFrameValues ? firstToValue : isFromToArray ? tweenToValue[1] : tweenToValue;
              const toValueFunc = isSetValue ? fromValueFunc : isFirstFrameValues || isFromToArray ? getValueResolver(toValue, target, ti, tl, prevSiblingTween) : null;
              if (toValueFunc) toFunc = toValueFunc;
              ({ t: toType, n: toNumber, u: toUnit, o: toOperator, d: toNumbers, s: toStrings } = decomposeRawValue(isSetValue ? resolvedFromValue : toValueFunc ? toValueFunc() : toValue));
              const originalValue = prevTween ? void 0 : getOriginalAnimatableValue(target, propName, tweenType, inlineValueStore);
              if (!prevTween) {
                inlineValue = inlineValueStore.value;
              }
              if (fromType === valueTypes.NUMBER) {
                if (!prevSibling) decomposeRawValue(originalValue);
                if ((prevSibling ? prevSibling._valueType : decomposedOriginalValue.t) === valueTypes.UNIT) {
                  fromType = valueTypes.UNIT;
                  fromUnit = prevSibling ? prevSibling._unit : decomposedOriginalValue.u;
                }
              }
            } else {
              if (hasToValue) {
                decomposeRawValue(tweenToValue);
              } else if (prevTween) {
                decomposeTweenValue(prevTween);
              } else {
                const useSibling = parent && prevSibling && prevSibling.parent.parent === parent;
                const originalValue = useSibling ? prevSibling._value : getOriginalAnimatableValue(target, propName, tweenType, inlineValueStore);
                if (!useSibling) {
                  inlineValue = inlineValueStore.value;
                }
                decomposeRawValue(originalValue);
              }
              ({ t: toType, n: toNumber, u: toUnit, o: toOperator, d: toNumbers, s: toStrings } = decomposedOriginalValue);
              if (hasFromValue) {
                decomposeRawValue(tweenFromValue);
              } else if (prevTween) {
                decomposeTweenValue(prevTween);
              } else {
                const useSibling = parent && prevSibling && prevSibling.parent.parent === parent;
                const originalValue = useSibling ? prevSibling._value : getOriginalAnimatableValue(target, propName, tweenType, inlineValueStore);
                if (!useSibling) {
                  inlineValue = inlineValueStore.value;
                }
                decomposeRawValue(originalValue);
              }
              ({ t: fromType, n: fromNumber, u: fromUnit, o: fromOperator, d: fromNumbers, s: fromStrings } = decomposedOriginalValue);
            }
            if (fromOperator) {
              let originalNumber;
              if (!prevSibling) {
                const originalValue = getOriginalAnimatableValue(target, propName, tweenType, inlineValueStore);
                inlineValue = inlineValueStore.value;
                originalNumber = decomposeRawValue(originalValue).n;
              } else {
                originalNumber = prevSibling._toNumber;
              }
              fromNumber = getRelativeValue(originalNumber, fromNumber, fromOperator);
            }
            if (toOperator) {
              toNumber = isSetValue ? fromNumber : getRelativeValue(fromNumber, toNumber, toOperator);
            }
            if (fromType !== toType) {
              if (fromType === valueTypes.COMPLEX || toType === valueTypes.COMPLEX) {
                if (fromType === valueTypes.COMPLEX) {
                  toStrings = cloneArray(fromStrings);
                  toNumbers = fromNumbers.map(() => toNumber);
                } else {
                  fromStrings = cloneArray(toStrings);
                  fromNumbers = toNumbers.map(() => fromNumber);
                }
                fromType = toType = valueTypes.COMPLEX;
              } else if (fromType === valueTypes.UNIT || toType === valueTypes.UNIT) {
                if (fromType === valueTypes.UNIT) toUnit = fromUnit;
                else fromUnit = toUnit;
                fromType = toType = valueTypes.UNIT;
              } else {
                if (fromType === valueTypes.COLOR) toNumbers = [0, 0, 0, 1];
                else fromNumbers = [0, 0, 0, 1];
                fromType = toType = valueTypes.COLOR;
              }
            }
            if (fromUnit !== toUnit) {
              if (toUnit) {
                fromNumber = convertValueUnit(
                  /** @type {DOMTarget} */
                  target,
                  fromNumber,
                  fromUnit,
                  toUnit,
                  fromType
                );
                fromUnit = toUnit;
              } else {
                toNumber = convertValueUnit(
                  /** @type {DOMTarget} */
                  target,
                  toNumber,
                  toUnit,
                  fromUnit,
                  toType
                );
                toUnit = fromUnit;
              }
            }
            if (toNumbers && fromNumbers && toNumbers.length !== fromNumbers.length) {
              if (fromNumbers.length > toNumbers.length) {
                toNumbers = fromNumbers.map((_, i) => isUnd(toNumbers[i]) ? 0 : toNumbers[i]);
                toStrings = cloneArray(fromStrings);
              } else {
                fromNumbers = toNumbers.map((_, i) => isUnd(fromNumbers[i]) ? 0 : fromNumbers[i]);
                fromStrings = cloneArray(toStrings);
              }
            }
            const tweenUpdateDuration = tweenDuration || minValue;
            const tweenSetter = adapterProp ? adapterProp.set : null;
            lastTweenChangeEndTime = round(tweenStartTime + tweenUpdateDuration, 7);
            const tween = {
              parent: this,
              property: propName,
              target,
              _value: null,
              _toFunc: toFunc,
              // Store noop in _fromFunc for a literal start value so no tween needs a _hasFromValue field.
              _fromFunc: fromFunc || (hasFromValue || isFromToArray || isFirstFrameValues ? noop : null),
              _ease: parseEase(tweenEasing),
              _fromNumbers: fromNumbers ? cloneArray(fromNumbers) : emptyArray,
              _toNumbers: toNumbers ? cloneArray(toNumbers) : emptyArray,
              _strings: toStrings ? cloneArray(toStrings) : emptyArray,
              _fromNumber: fromNumber,
              _toNumber: toNumber,
              _numbers: fromNumbers ? cloneArray(fromNumbers) : emptyArray,
              // For additive tween and animatables
              _number: fromNumber,
              // For additive tween and animatables
              _unit: toUnit,
              _modifier: tweenModifier,
              _currentTime: 0,
              _startTime: tweenStartTime,
              _updateDuration: tweenUpdateDuration,
              _changeDuration: tweenUpdateDuration,
              // NOTE: Investigate bit packing to stores ENUM / BOOL
              _tweenType: tweenType,
              _setter: tweenSetter,
              _valueType: toType,
              // Encode muting in fields the render gate reads, so render needs no mute check.
              _composition: tweenMuted ? compositionTypes.muted : tweenComposition,
              _isOverridden: tweenMuted ? overrideTypes.PERMANENT : overrideTypes.NONE,
              _keyStart: prevKeyTween && tweenComposition !== compositionTypes.blend ? tweenStartTime : -Infinity,
              _keyEnd: Infinity,
              _prevSibling: null,
              // The previous owner of the property in a timeline, or the blend tween added before this one
              _inlineValue: inlineValue,
              _prev: null,
              _next: null
            };
            if (tweenComposition !== compositionTypes.none) {
              composeTween(tween);
            }
            if (!tweenMuted) {
              const vt = tween._valueType;
              if (vt === valueTypes.COMPLEX) {
                tween._value = composeComplexValue(tween, 1, -1);
              } else if (vt === valueTypes.UNIT) {
                tween._value = `${tweenModifier(tween._toNumber)}${tween._unit}`;
              } else if (vt === valueTypes.COLOR) {
                tween._value = `rgba(${round(tweenModifier(toNumbers[0]), 0)},${round(tweenModifier(toNumbers[1]), 0)},${round(tweenModifier(toNumbers[2]), 0)},${tweenModifier(toNumbers[3])})`;
              } else {
                tween._value = tweenModifier(tween._toNumber);
              }
            }
            if (!firstTween) firstTween = tween;
            if (!tweenMuted) {
              prevTween = tween;
              if (tweenComposition !== compositionTypes.blend) {
                if (prevKeyTween) prevKeyTween._keyEnd = tweenStartTime;
                prevKeyTween = tween;
              }
            }
            addChild(this, tween);
          }
          if (firstTween && (isNaN(iterationDelay) || firstTween._startTime < iterationDelay)) {
            iterationDelay = firstTween._startTime;
          }
          if (isNaN(iterationDuration) || lastTweenChangeEndTime > iterationDuration) {
            iterationDuration = lastTweenChangeEndTime;
          }
        }
      }
    }
    if (!targetsLength) {
      console.warn(`No target found. Make sure the element you're trying to animate is accessible before creating your animation.`);
    }
    if (iterationDelay) {
      forEachChildren(this, (tween) => {
        tween._startTime -= iterationDelay;
        tween._keyStart -= iterationDelay;
        tween._keyEnd -= iterationDelay;
      });
      iterationDuration = round(iterationDuration - iterationDelay, 7);
    }
    if (!iterationDuration) {
      iterationDuration = minValue;
      this.iterationCount = 0;
    }
    this.targets = parsedTargets;
    this.id = !isUnd(id) ? id : JSAnimationId;
    this._duration = iterationDuration === minValue ? minValue : getTotalDuration(iterationDuration, this._loopDelay, this.iterationCount);
    this.onRender = animationMuted ? noop : onRender || animDefaults.onRender;
    initTweens(this, iterationDuration);
    this._delay = iterationDelay || 0;
    this._iterationDuration = iterationDuration;
    if (!this._autoplay && shouldTriggerRender) this.onRender(this);
  }
  /**
   * @return {this}
   */
  refresh() {
    refreshTweens(this);
    if (this.parent) this.parent.refreshTakeovers();
    return this;
  }
  /**
   * @param  {Number} newDuration
   * @return {this}
   */
  stretch(newDuration) {
    if (!isUnd(stretchAnimation(this, normalizeTime(toMs(newDuration)))) && this.parent) this.parent.updateDurationAndTakeovers();
    return this;
  }
  /**
   * Cancel the animation and revert all the values affected by this animation to their original state
   * @param {Boolean} [render] Pass false to restore the values without rendering the animation at 0
   * @return {this}
   */
  revert(render2 = true) {
    super.revert(render2);
    return revertValues(this);
  }
};

// node_modules/animejs/dist/modules/timeline/position.js
var updateTimelineDuration = (timeline, duration) => {
  if (isUnd(duration)) {
    duration = 0;
    for (let child = (
      /** @type {Renderable} */
      timeline._head
    ); child; child = child._next) {
      const end = child._offset + child._delay + child._duration;
      if (end > duration) duration = end;
    }
  }
  timeline._iterationDuration = duration = roundTime(duration);
  timeline._duration = getTotalDuration(duration, timeline._loopDelay, timeline.iterationCount);
  if (timeline.parent) updateTimelineDuration(timeline.parent);
};
var getPrevChildOffset = (timeline, timePosition) => {
  if (stringStartsWith(timePosition, "<")) {
    const prevAnimation = (
      /** @type {Tickable} */
      timeline._tail
    );
    return prevAnimation ? round(prevAnimation._offset + prevAnimation._delay + (timePosition[1] === "<" ? 0 : prevAnimation._duration), 7) : 0;
  }
};
var parseTimelinePosition = (timeline, timePosition) => {
  let tlDuration = timeline._iterationDuration;
  if (tlDuration === minValue) tlDuration = 0;
  if (isUnd(timePosition)) return tlDuration;
  if (isNum(+timePosition)) return toMs(+timePosition);
  const timePosStr = (
    /** @type {String} */
    timePosition
  );
  const prevOffset = getPrevChildOffset(timeline, timePosStr);
  const matchedRelativeOperator = relativeValuesExecRgx.exec(timePosStr);
  const split = matchedRelativeOperator ? timePosStr.split(matchedRelativeOperator[0]) : [timePosStr];
  const label = split[0] ? timeline.labels[split[0]] : void 0;
  const offset = !isUnd(prevOffset) ? prevOffset : isUnd(label) ? tlDuration : toMs(label);
  if (!matchedRelativeOperator) return offset;
  const operator = matchedRelativeOperator[0][0];
  return round(getRelativeValue(offset, operator === "*" ? +split[1] : toMs(+split[1]), operator), 7);
};

// node_modules/animejs/dist/modules/timeline/composition.js
var setPropertyOwner = (tween, isOverridden) => {
  for (let keyframe = tween; keyframe && keyframe.target === tween.target && keyframe.property === tween.property; keyframe = keyframe._next) {
    keyframe._isOverridden = isOverridden;
    keyframe._currentTime = NaN;
  }
};
var updateTimelineTakeovers = (timeline, time) => {
  const takeovers = timeline._takeovers;
  let index = timeline._takeoverIndex;
  while (index < takeovers.length && takeovers[index].time <= time) {
    const tween = takeovers[index++].tween;
    setPropertyOwner(tween._prevSibling, overrideTypes.TIMELINE);
    setPropertyOwner(tween, overrideTypes.NONE);
    timeline._changedOwners.push(tween);
  }
  while (index && takeovers[index - 1].time > time) {
    const tween = takeovers[--index].tween;
    setPropertyOwner(tween, overrideTypes.TIMELINE);
    setPropertyOwner(tween._prevSibling, overrideTypes.NONE);
    timeline._changedOwners.push(tween._prevSibling);
  }
  timeline._takeoverIndex = index;
};
var getCutTime = (animation, tweenStartTime) => animation._offset + (animation._reverse || animation._ease ? Math.min(tweenStartTime, 0) : tweenStartTime) / animation._speed;
var sampleTween = (tween, time, isSampled) => {
  const animation = tween.parent;
  const duration = animation._duration;
  const iterationDuration = animation._iterationDuration;
  const period = iterationDuration + animation._loopDelay;
  const localTime = (time - animation._offset) * animation._speed - animation._delay;
  const animationTime = duration <= minValue && localTime > 0 ? duration : clamp(localTime, 0, duration);
  const isCompleted = animationTime === duration;
  const iterationProgress = (animationTime + animation._reversed * animation._loopDelay) / period;
  const iteration = Math.min(~~(iterationProgress + abs(iterationProgress) * 1e-15), animation.iterationCount - 1);
  const elapsedTime = isCompleted ? duration : animationTime - iteration * period;
  let iterationTime = animation._reversed ^ (animation._alternate && iteration % 2) ? iterationDuration - elapsedTime : elapsedTime;
  if (animation._ease && iterationTime > 0 && iterationTime < iterationDuration) iterationTime = iterationDuration * animation._ease(iterationTime / iterationDuration) || 0;
  let keyframe = getFirstKeyframe(tween);
  while (keyframe._keyEnd <= iterationTime && keyframe._next && keyframe._next.target === keyframe.target && keyframe._next.property === keyframe.property) keyframe = keyframe._next;
  if (!isSampled) tween._value = composeTweenValue(keyframe, keyframe._ease(clamp(iterationTime - keyframe._startTime, 0, keyframe._changeDuration) / keyframe._updateDuration));
  return keyframe;
};
var removeTimelineTakeover = (tween) => {
  const timeline = (
    /** @type {Timeline} */
    tween.parent.parent
  );
  const takeovers = timeline._takeovers;
  for (let i = takeovers.length; i--; ) {
    const takeover = takeovers[i];
    if (takeover.tween === tween) {
      takeovers.splice(i, 1);
      if (i < timeline._takeoverIndex) timeline._takeoverIndex--;
    } else if (takeover.tween._prevSibling === tween) {
      takeover.tween._prevSibling = tween._prevSibling;
    }
  }
};
var getPreviousTimelineSibling = (sibling, cutTime) => {
  const tail = sibling;
  while (sibling) {
    const firstKeyframe = getFirstKeyframe(sibling);
    const siblingAnimation = firstKeyframe.parent;
    const siblingStartTime = siblingAnimation._offset + (siblingAnimation._delay + firstKeyframe._startTime) / siblingAnimation._speed;
    if (round(cutTime - siblingStartTime, 7) >= (firstKeyframe._fromFunc ? 0 : minValue)) break;
    sibling = firstKeyframe._prevSibling;
    overrideTween(firstKeyframe);
  }
  return sibling && sampleTween(sibling, cutTime, sibling === tail);
};
var addTimelineTakeover = (tween, prevSibling, tweenStartTime) => {
  const animation = tween.parent;
  const timeline = (
    /** @type {Timeline} */
    animation.parent
  );
  const takeovers = timeline._takeovers;
  const takeoverTime = round(tween._fromFunc ? animation._offset + tweenStartTime / animation._speed : getCutTime(animation, tweenStartTime), 7);
  let index = takeovers.length;
  while (index && takeovers[index - 1].time > takeoverTime) index--;
  updateTimelineTakeovers(timeline, -Infinity);
  takeovers.splice(index, 0, { time: takeoverTime, tween });
  tween._prevSibling = getFirstKeyframe(prevSibling);
  tween._isOverridden = overrideTypes.TIMELINE;
  animation._hasSimpleTweens = prevSibling.parent._hasSimpleTweens = false;
};
var renderChangedOwners = (timeline, muteCallbacks) => {
  const changedOwners = timeline._changedOwners;
  let hasRendered = 0;
  while (changedOwners.length) {
    const owner = changedOwners.pop();
    const ownerAnimation = owner.parent;
    if (isNaN(owner._currentTime) && !owner._isOverridden) {
      hasRendered += render(ownerAnimation, ownerAnimation._currentTime, muteCallbacks, 0, tickModes.FORCE);
    }
  }
  return hasRendered;
};
var recomposeTimelineTween = (tween) => {
  if (tween._composition === compositionTypes.replace && !tween._isOverridden) {
    const animation = tween.parent;
    const tweenStartTime = animation._delay + tween._startTime;
    const prevSibling = getFirstKeyframe(tween) === tween ? getPreviousSibling(tween.target, tween.property, animation, tweenStartTime) : null;
    composeTween(tween, tweenStartTime);
    if (prevSibling && tween._prevSibling && !tween._fromFunc) setFromValue(tween, sampleTween(prevSibling, getCutTime(animation, tweenStartTime))._value);
  }
};
var releaseTimelineTween = (tween) => {
  if (tween._composition === compositionTypes.replace) {
    const lookups = getReplaceLookups(tween.target);
    const sibling = lookups[tween.property];
    if (sibling && sibling.parent.parent === tween.parent.parent) lookups[tween.property] = null;
    tween._isOverridden = sibling && sibling.parent.parent !== tween.parent.parent && !tween.parent.parent._cancelled ? overrideTypes.PERMANENT : overrideTypes.NONE;
    tween._changeDuration = tween._updateDuration;
    tween._prevSibling = null;
    tween._currentTime = NaN;
  }
};
var rebuildTimelineTakeovers = (timeline) => {
  timeline._takeovers.length = timeline._takeoverIndex = 0;
  forEachChildren(timeline, (child) => forEachChildren(child, releaseTimelineTween));
  forEachChildren(timeline, (child) => forEachChildren(child, recomposeTimelineTween));
};

// node_modules/animejs/dist/modules/timeline/timeline.js
var renderFromValue = (child) => {
  for (let tween = (
    /** @type {JSAnimation} */
    child._head
  ); tween; tween = tween._next) {
    if (tween._fromFunc && !tween._isOverridden && tween._keyStart === -Infinity) {
      render(child, 0, 1, 0, tickModes.FORCE);
      break;
    }
  }
};
var seekTimerTarget = (timer, time, _, muteCallbacks) => {
  timer.seek(time, muteCallbacks);
};
function addTlChild(childParams, tl, timePosition, targets, index, allTargets) {
  const isSetter = isNum(childParams.duration) && toMs(
    /** @type {Number} */
    childParams.duration
  ) <= minValue;
  const adjustedPosition = isSetter ? Math.max(timePosition, 0) - minValue : timePosition;
  const tlChild = targets ? new JSAnimation(
    targets,
    /** @type {AnimationParams} */
    childParams,
    tl,
    adjustedPosition,
    false,
    index,
    allTargets
  ) : new Timer(
    /** @type {TimerParams} */
    childParams,
    tl,
    adjustedPosition
  );
  if ("currentTime" in childParams || "keyframes" in childParams) forEachChildren(tlChild, (tween) => {
    if (tween.property === "currentTime" && tween.target instanceof Timer) tween._setter = seekTimerTarget;
  });
  if (tlChild._iterationDuration <= minValue) tlChild._iterationDuration = 0;
  if (tl.composition) tlChild.init(true);
  tlChild._currentTime = min(tlChild._currentTime, 0);
  renderFromValue(tlChild);
  resetTimerProperties(tlChild, false, !!tl._reversed);
  addChild(tl, tlChild);
  updateTimelineDuration(tl, Math.max(tl._iterationDuration, tlChild._offset + tlChild._delay + tlChild._duration));
  return tlChild;
}
function initAfterAdd(tl, firstAdded) {
  if (tl.composition && (tl.began || tl._head === firstAdded)) tl.init(true);
}
function addTlAnimation(tl, targets, childParams, position, added) {
  const staggeredPosition = isFnc(position) ? position : null;
  if (staggeredPosition) {
    const parsedTargetsArray = parseTargets(targets);
    const tlDuration = tl._duration;
    const tlIterationDuration = tl._iterationDuration;
    const id = childParams.id;
    let i = 0;
    let firstAdded = null;
    parsedTargetsArray.forEach((target) => {
      const staggeredChildParams = { ...childParams };
      tl._duration = tlDuration;
      tl._iterationDuration = tlIterationDuration;
      if (!isUnd(id)) staggeredChildParams.id = id + "-" + i;
      const staggeredTimePosition = parseTimelinePosition(tl, staggeredPosition(target, i, parsedTargetsArray, null, tl));
      const child = addTlChild(
        staggeredChildParams,
        tl,
        staggeredTimePosition,
        target,
        i,
        parsedTargetsArray
      );
      if (added) added.push(child);
      if (!i) firstAdded = child;
      i++;
    });
    updateTimelineDuration(tl);
    return firstAdded;
  } else {
    const resolvedPosition = position && /** @type {TweakRegister} */
    position.type ? (
      /** @type {TweakRegister} */
      position.defaultValue
    ) : position;
    const child = addTlChild(
      childParams,
      tl,
      parseTimelinePosition(tl, resolvedPosition),
      targets
    );
    if (added) added.push(child);
    return child;
  }
}
function syncChild(tl, child, position, muted, id, added) {
  if (isUnd(child) || child && isUnd(child.pause)) return;
  muted = tl.muted || setValue(muted, tl.defaults.muted);
  if (!muted) child.pause();
  const effect = (
    /** @type {globalThis.Animation} */
    child.effect
  );
  const time = effect ? +effect.getTiming().duration : (
    /** @type {Tickable} */
    child.duration
  );
  if (!muted && !isUnd(
    /** @type {WAAPIAnimation} */
    child.persist
  )) child.persist = true;
  tl._hasChildren = true;
  initAfterAdd(tl, addTlAnimation(tl, child, { id, muted, currentTime: [0, time], duration: effect ? fromMs(time) : time, delay: 0, ease: "linear", playbackEase: "linear" }, position, added));
}
function addTlTimer(tl, parameters, position) {
  tl._hasChildren = true;
  const child = addTlChild(parameters, tl, parseTimelinePosition(tl, position));
  initAfterAdd(tl, child);
  return child;
}
var clearBegan = (child) => {
  child.began = false;
};
var TLId = 0;
var Timeline = class extends Timer {
  /**
   * @param {TimelineParams} [parameters]
   */
  constructor(parameters = {}) {
    super(
      /** @type {TimerParams&TimelineParams} */
      parameters,
      null,
      0
    );
    this._head;
    this._tail;
    ++TLId;
    this.id = !isUnd(parameters.id) ? parameters.id : TLId;
    this._duration = 0;
    this.labels = /* @__PURE__ */ Object.create(null);
    const defaultsParams = parameters.defaults;
    const globalDefaults = globals.defaults;
    this.defaults = defaultsParams ? mergeObjects(defaultsParams, globalDefaults) : globalDefaults;
    this.composition = setValue(parameters.composition, true);
    this.onRender = this.muted ? noop : parameters.onRender || globalDefaults.onRender;
    const tlPlaybackEase = setValue(parameters.playbackEase, globalDefaults.playbackEase);
    this._ease = tlPlaybackEase ? parseEase(tlPlaybackEase) : null;
    this._takeovers = [];
    this._takeoverIndex = 0;
    this._changedOwners = [];
    this._iterationDuration = 0;
  }
  /**
   * @overload
   * @param {TargetsParam} a1
   * @param {AnimationParams} a2
   * @param {TimelinePosition|StaggerFunction<Number|String>|TweakRegister} [a3]
   * @return {this}
   *
   * @overload
   * @param {TimerParams} a1
   * @param {TimelinePosition} [a2]
   * @return {this}
   *
   * @param {TargetsParam|TimerParams} a1
   * @param {TimelinePosition|AnimationParams} a2
   * @param {TimelinePosition|StaggerFunction<Number|String>|TweakRegister} [a3]
   */
  add(a1, a2, a3) {
    const isAnim = isObj(a2);
    const isTimer = isObj(a1);
    if (isAnim || isTimer) {
      this._hasChildren = true;
      if (isAnim) {
        const childParams = (
          /** @type {AnimationParams} */
          a2
        );
        const editorHook = globals.editor && globals.editor.addTimelineChild;
        if (editorHook && editorHook(
          this,
          /** @type {TargetsParam} */
          a1,
          childParams,
          a3,
          (targets, params, position) => {
            const added = [];
            initAfterAdd(this, addTlAnimation(this, targets, params, position, added));
            return added;
          }
        )) return this;
        initAfterAdd(this, addTlAnimation(
          this,
          /** @type {TargetsParam} */
          a1,
          childParams,
          a3
        ));
      } else {
        const editorHook = globals.editor && globals.editor.addTimelineTimer;
        const timerPosition = (
          /** @type {TimelinePosition} */
          a2
        );
        if (editorHook) editorHook(a1, timerPosition, this, (params, position = timerPosition) => [addTlTimer(this, params, position)]);
        else addTlTimer(
          this,
          /** @type {TimerParams} */
          a1,
          timerPosition
        );
      }
      return this;
    }
  }
  /**
   * Schedules a timer or animation on this timeline. Pass a target, an array of targets,
   * or an object with `target`, optional `id`, and optional `muted` properties.
   * @param {TimelineSyncTarget|Array<TimelineSyncTarget>|TimelineSyncParams} [synced]
   * @param {TimelinePosition|StaggerFunction<Number|String>} [position]
   * @return {this}
   */
  sync(synced, position) {
    const parameters = (
      /** @type {TimelineSyncParams} */
      isObj(synced) && Object.hasOwn(synced, "target") && !isFnc(
        /** @type {TimelineSyncTarget} */
        synced.pause
      ) ? synced : { target: synced }
    );
    const target = parameters.target;
    const multiple = isArr(target);
    if (isUnd(target) || !multiple && target && isUnd(target.pause)) return this;
    const build = (resolved, options = parameters) => {
      const added = [];
      if (multiple) {
        const children = (
          /** @type {Array<Tickable|WAAPIAnimation|globalThis.Animation>} */
          target
        );
        for (let i = 0, l = children.length; i < l; i++) {
          const child = (
            /** @type {Tickable} */
            children[i]
          );
          const childPosition = (
            /** @type {TimelinePosition} */
            isFnc(resolved) ? resolved(child, i, children, null, this) : resolved
          );
          syncChild(this, child, childPosition, options.muted, void 0, added);
        }
      } else {
        syncChild(
          this,
          /** @type {Tickable|WAAPIAnimation|globalThis.Animation} */
          target,
          resolved,
          options.muted,
          options.id,
          added
        );
      }
      return added;
    };
    const editor = globals.editor;
    const syncHook = editor && editor.addTimelineSync;
    if (syncHook) syncHook(target, parameters, position, this, build);
    else build(position);
    return this;
  }
  /**
   * @param  {TargetsParam} targets
   * @param  {AnimationParams} parameters
   * @param  {TimelinePosition|StaggerFunction<Number|String>|TweakRegister} [position]
   * @return {this}
   */
  set(targets, parameters, position) {
    if (isUnd(parameters)) return this;
    parameters.duration = 0;
    parameters.composition = compositionTypes.replace;
    return this.add(targets, parameters, position);
  }
  /**
   * Schedules a callback at a timeline position. Pass a callback directly or an object
   * with `callback`, optional `id`, and optional `muted` properties.
   * @param {Callback<this, void>|TimelineCallParams<this>} callback
   * @param {TimelinePosition} [position]
   * @return {this}
   */
  call(callback, position) {
    const parameters = (
      /** @type {TimelineCallParams<this>} */
      isObj(callback) ? callback : {}
    );
    const onComplete = isFnc(callback) ? callback : parameters.callback;
    if (!isFnc(onComplete)) return this;
    const build = (resolved, options = parameters) => [addTlTimer(this, {
      id: options.id,
      muted: options.muted,
      duration: 0,
      delay: 0,
      onComplete: () => onComplete(this)
    }, resolved)];
    const editor = globals.editor;
    if (editor && editor.addTimelineCall) editor.addTimelineCall(onComplete, parameters, position, this, build);
    else build(position);
    return this;
  }
  /**
   * Names a timeline position for use in later additions. Reusing a name updates its position.
   * @param {String} labelName
   * @param {TimelinePosition} [position]
   * @return {this}
   */
  label(labelName, position) {
    if (isUnd(labelName) || labelName && !isStr(labelName)) return this;
    const editor = globals.editor;
    if (editor && editor.addTimelineLabel) position = editor.addTimelineLabel(labelName, position, this);
    this.labels[labelName] = fromMs(parseTimelinePosition(this, position));
    return this;
  }
  /**
   * @param  {TargetsParam} targets
   * @param  {String} [propertyName]
   * @return {this}
   */
  remove(targets, propertyName) {
    removeTargetsFromRenderable(parseTargets(targets), this, propertyName);
    return this;
  }
  /**
   * @param  {Number} newDuration
   * @return {this}
   */
  stretch(newDuration) {
    const timeScale = newDuration > 0 && stretchTimer(this, normalizeTime(toMs(newDuration)));
    if (!timeScale) return this;
    const labels = this.labels;
    forEachChildren(this, (child) => {
      const end = roundTime((child._offset + child._delay + child._duration) * timeScale);
      stretchAnimation(child, child._iterationDuration ? child._duration * timeScale : minValue);
      child._offset = end - child._delay - child._duration;
    });
    for (let labelName in labels) labels[labelName] = fromMs(roundTime(labels[labelName] * globals.timeScale * timeScale));
    for (let i = 0, takeovers = this._takeovers, l = takeovers.length; i < l; i++) takeovers[i].time = roundTime(takeovers[i].time * timeScale);
    return this;
  }
  // The core reaches the timeline code through these methods so an import of animate alone leaves it out.
  /**
   * @internal
   * @param {Number} time
   * @param {Number} muteCallbacks
   * @param {Number} internalRender
   * @param {tickModes} tickMode
   * @param {Number} previousIteration The iteration of the timeline before its own render
   */
  renderChildren(time, muteCallbacks, internalRender, tickMode, previousIteration) {
    const tlIsRunningBackwards = this.backwards;
    const tlChildrenTime = internalRender ? time : this._iterationTime;
    let tlChildrenHasRendered = 0;
    if (!internalRender && this._currentIteration !== previousIteration) {
      const tlIterationDuration = this._iterationDuration;
      const isTurn = !!(this._alternate && this._currentIteration - previousIteration & 1);
      const wasRunningBackwards = this.backwards = isTurn !== tlIsRunningBackwards;
      forEachChildren(this, (child2) => {
        const isSetter = child2._duration <= minValue;
        const childEndTime = child2._offset + child2._delay + child2._duration;
        if (child2.completed === wasRunningBackwards && (isSetter || !wasRunningBackwards)) {
          render(child2, wasRunningBackwards ? -maxValue : maxValue, muteCallbacks, 0, tickModes.FORCE);
        }
        const isOnTurnEdge = isTurn && isSetter && (wasRunningBackwards ? childEndTime <= 0 : childEndTime >= tlIterationDuration);
        child2.began = child2.completed = isOnTurnEdge ? !tlIsRunningBackwards : tlIsRunningBackwards;
      }, wasRunningBackwards);
      this.backwards = tlIsRunningBackwards;
      if (!muteCallbacks) this.onLoop(this);
    }
    if (!internalRender && this._takeovers.length) updateTimelineTakeovers(this, tlChildrenTime);
    const tlTakeoverIndex = this._takeoverIndex;
    let child = (
      /** @type {JSAnimation} */
      tlIsRunningBackwards ? this._tail : this._head
    );
    while (child) {
      const next = (
        /** @type {JSAnimation} */
        tlIsRunningBackwards ? child._prev : child._next
      );
      const childLocalTime = (tlChildrenTime - child._offset) * child._speed - child._delay;
      const childTime = childLocalTime > 0 && abs(childLocalTime - child._duration) < timeTolerance ? child._duration : abs(childLocalTime) < timeTolerance ? 0 : childLocalTime;
      const childTickMode = child._fps < this._fps && tickMode !== tickModes.FORCE && engine._ticking ? child.requestTick(engine._currentTime, engine._deltaTime) : tickMode;
      if (this._takeoverIndex !== tlTakeoverIndex) updateTimelineTakeovers(this, tlChildrenTime);
      tlChildrenHasRendered += render(child, childTime, muteCallbacks, internalRender, childTickMode);
      child = next;
    }
    tlChildrenHasRendered += renderChangedOwners(this, muteCallbacks);
    if (!muteCallbacks && tlChildrenHasRendered) this.onRender(this);
    if (time <= 0) {
      this.began = false;
      forEachChildren(this, clearBegan);
    }
    if (this._currentTime >= this._duration) {
      this.paused = true;
      if (!this.completed) {
        this.completed = true;
        if (!muteCallbacks) {
          this.onComplete(this);
          this._resolve(this);
        }
      }
    }
  }
  /**
   * @internal
   * @param {Number} time
   */
  updateTakeovers(time) {
    updateTimelineTakeovers(this, time);
  }
  /**
   * @internal
   * @param  {Tween} sibling
   * @param  {JSAnimation} animation
   * @param  {Number} tweenStartTime
   * @return {Tween}
   */
  getSiblingAtCut(sibling, animation, tweenStartTime) {
    return getPreviousTimelineSibling(sibling, getCutTime(animation, tweenStartTime));
  }
  /**
   * @internal
   * @param  {Tween} sibling
   * @param  {JSAnimation} animation
   * @param  {Number} tweenStartTime
   * @param  {Number} [sampledTime] The time of the last sample of the sibling
   * @return {Number} The time of the timeline at which the sibling is sampled
   */
  sampleAtCut(sibling, animation, tweenStartTime, sampledTime) {
    const cutTime = getCutTime(animation, tweenStartTime);
    if (cutTime !== sampledTime) sampleTween(sibling, cutTime);
    return cutTime;
  }
  /**
   * @internal
   * @param {Tween} tween
   * @param {Tween} prevSibling
   * @param {Number} tweenStartTime
   */
  addTakeover(tween, prevSibling, tweenStartTime) {
    addTimelineTakeover(tween, prevSibling, tweenStartTime);
  }
  /**
   * @internal
   * @param {Tween} tween
   */
  removeTakeover(tween) {
    removeTimelineTakeover(tween);
  }
  /**
   * Composes the children again after a revival, a removal or a stretch, each one can change the owner of a property.
   * @internal
   */
  rebuildTakeovers() {
    forEachChildren(this, (child) => {
      child._currentTime = min(child._currentTime, child._duration);
    });
    rebuildTimelineTakeovers(this);
    forEachChildren(this, (child) => {
      if (child._currentTime < 0) renderFromValue(child);
    });
  }
  /**
   * Composes the children again after a refresh, no property changes its owner, so a child that rests renders no new value.
   * @internal
   */
  refreshTakeovers() {
    if (this._takeovers.length) rebuildTimelineTakeovers(this);
  }
  /**
   * @internal
   * @param {Number} duration
   */
  updateDuration(duration) {
    updateTimelineDuration(this, duration);
  }
  /**
   * Updates the duration and the takeovers after a child stretches alone or loses tweens.
   * @internal
   * @param {Number} [duration]
   */
  updateDurationAndTakeovers(duration) {
    updateTimelineDuration(this, duration);
    if (this._takeovers.length) this.rebuildTakeovers();
  }
  /**
   * @return {this}
   */
  refresh() {
    forEachChildren(this, (child) => {
      if (
        /** @type {JSAnimation} */
        child.refresh
      ) refreshTweens(
        /** @type {JSAnimation} */
        child
      );
    });
    this.refreshTakeovers();
    return this;
  }
  /**
   * @param  {Boolean} [softReset]
   * @return {this}
   */
  reset(softReset = false) {
    super.reset(softReset);
    forEachChildren(this, (child) => resetTimerProperties(child, softReset, !!this._reversed));
    return this;
  }
  /**
   * @param {Boolean} [render] Pass false to restore the values without rendering the timeline at 0
   * @return {this}
   */
  revert(render2 = true) {
    super.revert(render2);
    return revertValues(this);
  }
};
var createTimeline = (parameters) => {
  if (globals.editor) {
    return (
      /** @type {Timeline} */
      /** @type {unknown} */
      globals.editor.addTimeline(parameters)
    );
  }
  return new Timeline(parameters).init();
};

// node_modules/animejs/dist/modules/utils/random.js
var _seed = 0;
var randomNumber = (min2 = 0, max2 = 1, decimalLength = 0) => {
  const m = 10 ** decimalLength;
  return Math.floor((Math.random() * (max2 - min2 + 1 / m) + min2) * m) / m;
};
var createSeededRandom = (seed, seededMin = 0, seededMax = 1, seededDecimalLength = 0) => {
  let t = seed === void 0 ? _seed++ : seed;
  const draw = (min2, max2, decimalLength) => {
    t += 1831565813;
    t = Math.imul(t ^ t >>> 15, t | 1);
    t ^= t + Math.imul(t ^ t >>> 7, t | 61);
    const m = 10 ** decimalLength;
    return Math.floor((((t ^ t >>> 14) >>> 0) / 4294967296 * (max2 - min2 + 1 / m) + min2) * m) / m;
  };
  function rng(minOrOpts = seededMin, max2 = seededMax, decimalLength = seededDecimalLength) {
    if (minOrOpts !== null && typeof minOrOpts === "object") {
      const opts = minOrOpts;
      const optsMin = opts.min == null ? seededMin : opts.min;
      const optsMax = opts.max == null ? seededMax : opts.max;
      const optsDecimals = opts.decimals == null ? seededDecimalLength : opts.decimals;
      return opts.perTarget ? () => draw(optsMin, optsMax, optsDecimals) : draw(optsMin, optsMax, optsDecimals);
    }
    return draw(minOrOpts, max2, decimalLength);
  }
  return rng;
};
var createRandomGenerator = (opts) => {
  const min2 = opts.min == null ? 0 : opts.min;
  const max2 = opts.max == null ? 1 : opts.max;
  const decimals = opts.decimals == null ? 0 : opts.decimals;
  if (opts.seed === void 0 || opts.seed === false) return () => randomNumber(min2, max2, decimals);
  const rng = createSeededRandom(
    /** @type {Number} */
    opts.seed,
    min2,
    max2,
    decimals
  );
  return () => (
    /** @type {Number} */
    rng()
  );
};
var resolveRandomFromOpts = (opts) => {
  const generator = createRandomGenerator(opts);
  return opts.perTarget ? generator : generator();
};
var randomTweakable = makeTweakable("Random", "random", resolveRandomFromOpts);
function random(min2 = 0, max2 = 1, decimalLength = 0) {
  if (min2 !== null && typeof min2 === "object") return randomTweakable(
    /** @type {RandomParams} */
    min2
  );
  return randomNumber(
    /** @type {Number} */
    min2,
    max2,
    decimalLength
  );
}
var shuffle = (items, rng = (
  /** @type {RandomFunction} */
  random
)) => {
  let m = items.length, t, i;
  while (m) {
    i = rng(0, --m);
    t = items[m];
    items[m] = items[i];
    items[i] = t;
  }
  return items;
};

// node_modules/animejs/dist/modules/utils/stagger.js
var staggerFactory = (val, params = {}) => {
  let values = [];
  let maxValue2 = 0;
  let cachedOffset;
  let timelineOffset;
  let jitterSamples = null;
  const from = params.from;
  const reversed = params.reversed;
  const ease = params.ease;
  const hasEasing = !isUnd(ease);
  const hasSpring = hasEasing && !isUnd(
    /** @type {Spring} */
    ease.ease
  );
  const staggerEase = hasSpring ? (
    /** @type {Spring} */
    ease.ease
  ) : hasEasing ? parseEase(ease) : null;
  const grid = params.grid;
  const autoGrid = grid === true;
  const axis = params.axis;
  const customTotal = params.total;
  const fromFirst = isUnd(from) || from === 0 || from === "first";
  const fromCenter = from === "center";
  const fromLast = from === "last";
  const fromRandom = from === "random";
  const fromArr = isArr(from);
  const isRange = isArr(val);
  const useProp = params.use;
  const val1 = isRange ? parseNumber(val[0]) : parseNumber(val);
  const val2 = isRange ? parseNumber(val[1]) : 0;
  const unitMatch = unitsExecRgx.exec((isRange ? val[1] : val) + emptyString);
  const start = params.start || 0;
  const seed = params.seed;
  const hasSeed = !isUnd(seed) && seed !== false;
  const rng = hasSeed ? createSeededRandom(seed === true ? 0 : (
    /** @type {Number} */
    seed
  )) : random;
  const jitter = params.jitter;
  const hasJitter = !isUnd(jitter);
  const jitterIsArr = isArr(jitter);
  const jitterStart = jitterIsArr ? (
    /** @type {[Number,Number]} */
    jitter[0]
  ) : (
    /** @type {Number} */
    jitter || 0
  );
  const jitterEnd = jitterIsArr ? (
    /** @type {[Number,Number]} */
    jitter[1]
  ) : (
    /** @type {Number} */
    jitter || 0
  );
  let fromIndex = fromFirst ? 0 : isNum(from) ? from : 0;
  return (target, i, t, _, tl) => {
    const [registeredTarget] = registerTargets(target);
    const total = isUnd(customTotal) ? t.length : customTotal;
    const customIndex = !isUnd(useProp) ? isFnc(useProp) ? useProp(registeredTarget, i, total) : getOriginalAnimatableValue(registeredTarget, useProp) : false;
    const resolvedIndex = isNum(customIndex) || isStr(customIndex) && isNum(+customIndex) ? +customIndex : i;
    const staggerIndex = resolvedIndex >= 0 && resolvedIndex < total ? resolvedIndex : i;
    if (fromCenter) fromIndex = (total - 1) / 2;
    if (fromLast) fromIndex = total - 1;
    if (!values.length) {
      if (autoGrid) {
        let hasPositions = true;
        let has3D = false;
        let minPosX = Infinity;
        let minPosY = Infinity;
        let minPosZ = Infinity;
        let maxPosX = -Infinity;
        let maxPosY = -Infinity;
        let maxPosZ = -Infinity;
        const pxArr = [];
        const pyArr = [];
        const pzArr = [];
        for (let index = 0; index < total; index++) {
          const el = t[index];
          let px = 0;
          let py = 0;
          let pz = 0;
          let found = false;
          if (el && isFnc(el.getBoundingClientRect)) {
            const rect = el.getBoundingClientRect();
            px = rect.left + rect.width / 2;
            py = rect.top + rect.height / 2;
            found = true;
          } else {
            const obj = (
              /** @type {JSTarget} */
              el
            );
            if (obj && isNum(obj.x) && isNum(obj.y)) {
              px = obj.x;
              py = obj.y;
              if (isNum(obj.z)) {
                pz = obj.z;
                has3D = true;
              }
              found = true;
            }
          }
          if (!found) {
            hasPositions = false;
            break;
          }
          pxArr.push(px);
          pyArr.push(py);
          pzArr.push(pz);
          if (px < minPosX) minPosX = px;
          if (py < minPosY) minPosY = py;
          if (pz < minPosZ) minPosZ = pz;
          if (px > maxPosX) maxPosX = px;
          if (py > maxPosY) maxPosY = py;
          if (pz > maxPosZ) maxPosZ = pz;
        }
        if (hasPositions) {
          let fX = pxArr[0];
          let fY = pyArr[0];
          let fZ = pzArr[0];
          if (fromArr) {
            fX = minPosX + from[0] * (maxPosX - minPosX);
            fY = minPosY + from[1] * (maxPosY - minPosY);
            fZ = has3D ? minPosZ + (from.length >= 3 ? from[2] : 0.5) * (maxPosZ - minPosZ) : 0;
          } else if (fromCenter) {
            fX = (minPosX + maxPosX) / 2;
            fY = (minPosY + maxPosY) / 2;
            fZ = (minPosZ + maxPosZ) / 2;
          } else if (fromLast) {
            fX = pxArr[total - 1];
            fY = pyArr[total - 1];
            fZ = pzArr[total - 1];
          } else if (isNum(from)) {
            fX = pxArr[from];
            fY = pyArr[from];
            fZ = pzArr[from];
          }
          for (let index = 0; index < total; index++) {
            const distanceX = fX - pxArr[index];
            const distanceY = fY - pyArr[index];
            const distanceZ = fZ - pzArr[index];
            let value = sqrt(distanceX * distanceX + distanceY * distanceY + (has3D ? distanceZ * distanceZ : 0));
            if (axis === "x") value = -distanceX;
            if (axis === "y") value = -distanceY;
            if (axis === "z") value = -distanceZ;
            values.push(value);
          }
          let minDist = Infinity;
          for (let index = 0; index < total; index++) {
            const absVal = abs(values[index]);
            if (absVal > 0 && absVal < minDist) minDist = absVal;
          }
          if (minDist > 0 && minDist < Infinity) {
            for (let index = 0; index < total; index++) {
              values[index] = values[index] / minDist;
            }
          }
        } else {
          for (let index = 0; index < total; index++) {
            values.push(abs(fromIndex - index));
          }
        }
      } else {
        for (let index = 0; index < total; index++) {
          if (!grid) {
            values.push(abs(fromIndex - index));
          } else {
            const is3D = grid.length === 3;
            const layerSize = grid[0] * grid[1];
            let fromX, fromY, fromZ;
            if (fromArr) {
              fromX = from[0] * (grid[0] - 1);
              fromY = from[1] * (grid[1] - 1);
              fromZ = is3D ? (from.length >= 3 ? from[2] : 0.5) * (grid[2] - 1) : 0;
            } else if (fromCenter) {
              fromX = (grid[0] - 1) / 2;
              fromY = (grid[1] - 1) / 2;
              fromZ = is3D ? (grid[2] - 1) / 2 : 0;
            } else {
              fromX = fromIndex % grid[0];
              fromY = floor(fromIndex / grid[0]) % grid[1];
              fromZ = is3D ? floor(fromIndex / layerSize) : 0;
            }
            const toX = index % grid[0];
            const toY = floor(index / grid[0]) % grid[1];
            const toZ = is3D ? floor(index / layerSize) : 0;
            const distanceX = fromX - toX;
            const distanceY = fromY - toY;
            const distanceZ = fromZ - toZ;
            let value = sqrt(distanceX * distanceX + distanceY * distanceY + (is3D ? distanceZ * distanceZ : 0));
            if (axis === "x") value = -distanceX;
            if (axis === "y") value = -distanceY;
            if (axis === "z") value = -distanceZ;
            values.push(value);
          }
        }
      }
      maxValue2 = values[0];
      for (let k = 1; k < total; k++) if (values[k] > maxValue2) maxValue2 = values[k];
      if (staggerEase || reversed) {
        for (let k = 0; k < total; k++) {
          let v = values[k];
          if (staggerEase) v = staggerEase(v / maxValue2) * maxValue2;
          if (reversed) v = axis ? -v : abs(maxValue2 - v);
          values[k] = v;
        }
      }
      if (hasJitter) {
        jitterSamples = new Array(total);
        for (let k = 0; k < total; k++) jitterSamples[k] = rng(-1, 1, 4);
      }
      if (fromRandom) values = shuffle(values, rng);
    }
    const spacing = isRange ? (val2 - val1) / maxValue2 : val1;
    if (isUnd(cachedOffset)) {
      const fromTimeline = tl && !isNum(params.start);
      timelineOffset = fromTimeline ? parseTimelinePosition(tl, params.start) : 0;
      cachedOffset = fromTimeline ? 0 : (
        /** @type {Number} */
        start
      );
      if (isRange) cachedOffset += val1;
    }
    let output = cachedOffset + (spacing * round(values[staggerIndex], 2) || 0);
    if (hasJitter) {
      const progress = maxValue2 ? values[staggerIndex] / maxValue2 : 0;
      const jitterMagnitude = jitterStart + (jitterEnd - jitterStart) * progress;
      output = /** @type {Number} */
      output + jitterSamples[staggerIndex] * jitterMagnitude;
    }
    output = round(
      /** @type {Number} */
      output,
      7
    );
    if (timelineOffset) output = fromMs(timelineOffset + toMs(output));
    if (params.modifier) output = params.modifier(
      /** @type {Number} */
      output
    );
    if (unitMatch) output = `${output}${unitMatch[2]}`;
    return output;
  };
};
var stagger = (
  /** @type {typeof staggerFactory} */
  makeTweakable("Stagger", "stagger", staggerFactory)
);

// samples/s07_m07_animejs/page.src.js
import { loadTimeline, register, seg, outCubic, inOutCubic, clamp as clamp2, fmt } from "../kit/kit.js";
var VALUES = [3, 8, 12, 17, 21, 26, 30, 35, 41, 47, 52, 58, 63, 70, 77, 85];
var $ = (id) => document.getElementById(id);
window.studioReady = (async () => {
  const T = await loadTimeline();
  const E = T.ev;
  const STEP = T.params.step;
  const ms = (s) => Math.round(s * 1e3);
  const row = $("row");
  VALUES.forEach((v, i) => row.insertAdjacentHTML("beforeend", `<div class="cell" style="left:${i * 108}px"><span class="v">${v}</span><span class="idx">${i}</span></div>`));
  const cells = [...row.children];
  const st = { n: 0, items: 1e3, checks: 1e3, cam: 0 };
  const tl = createTimeline({ autoplay: false, defaults: { ease: "outCubic" } });
  tl.add(["#t1", "#t2"], { opacity: [0, 1], translateY: [24, 0], duration: 500, delay: stagger(140) }, ms(E.title - 0.4));
  tl.add(cells, { opacity: [0, 1], translateY: [40, 0], duration: 450, delay: stagger(30) }, ms(E.title));
  tl.add("#ptr", { opacity: [0, 1], duration: 250 }, ms(E.walk - 0.5));
  tl.add("#cntWrap", { opacity: [0, 1], duration: 300 }, ms(E.walk - 0.4));
  for (let i = 0; i <= 12; i++) {
    const at = ms(E.walk + i * STEP);
    if (i) tl.add("#ptr", { translateX: i * 108, duration: ms(STEP * 0.7), ease: "inOutCubic" }, at - ms(STEP * 0.7));
    tl.add(cells[i], { scale: [1, 1.14, 1], duration: 300 }, at);
    if (i < 12) tl.add(cells[i], { backgroundColor: "#DCD5C7", color: "#8C8577", borderColor: "#8C8577", duration: 200 }, at + 200);
    else tl.add(cells[i], { backgroundColor: "#2EC4B6", color: "#FFFFFF", duration: 250 }, at + 60);
    tl.add(st, { n: i + 1, duration: 120, ease: "linear" }, at);
  }
  tl.add("#badge", { opacity: [0, 1], translateX: [40, 0], duration: 450 }, ms(E.unsorted - 0.5));
  tl.add("#badge", { opacity: 0, duration: 300 }, ms(E.thousand - 0.3));
  tl.add("#verdict", { opacity: [0, 1], translateY: [30, 0], duration: 450 }, ms(E.thousand - 0.2));
  tl.add(st, { checks: [1e3, 1e3], duration: 10 }, ms(E.thousand2));
  tl.add(st, { items: [1e3, 1e6], checks: [1e3, 1e6], duration: ms(E.million2 - E.million + 0.4), ease: "inOutCubic" }, ms(E.million - 0.1));
  tl.add(["#cntWrap", "#verdict", "#ptr"], { opacity: 0, duration: 350 }, ms(E.notice - 0.3));
  tl.add(cells.map((c) => c.querySelector(".v")), { color: ["#1B1F2A", "#E0A100", "#1B1F2A"], scale: [1, 1.25, 1], duration: 600, delay: stagger(70) }, ms(E.notice + 0.2));
  tl.add(cells, { backgroundColor: "#FFFBF2", color: "#1B1F2A", borderColor: "#1B1F2A", duration: 400 }, ms(E.notice));
  tl.add("#sortedTag", { opacity: [0, 1], translateY: [16, 0], duration: 400 }, ms(E.sorted2 - 0.2));
  tl.add("#sortedTag", { opacity: 0, duration: 300 }, ms(E.ignored - 0.1));
  tl.add(["#t1", "#t2", "#ignoredTag"], { opacity: 0, duration: 350 }, ms(E.threw - 0.75));
  tl.add("#ignoredTag", { opacity: [0, 1], translateY: [16, 0], duration: 400 }, ms(E.ignored + 0.2));
  tl.add("#phrase", { opacity: [0, 1], translateY: [30, 0], duration: 500 }, ms(E.order - 0.45));
  tl.add("#ord", { color: ["#1B1F2A", "#E0A100"], textShadow: ["0 0 0 rgba(245,183,49,0)", "0 0 34px rgba(245,183,49,.9)"], duration: 450 }, ms(E.order - 0.05));
  tl.add("#ord", { color: "#8C8577", textShadow: "0 0 0 rgba(245,183,49,0)", duration: 300 }, ms(E.threw + 0.3));
  tl.add(st, { cam: [0, 1], duration: ms(2.2), ease: "inOutCubic" }, ms(E.threw - 0.6));
  const sp = $("sp");
  const L = sp.getTotalLength();
  sp.style.strokeDasharray = L;
  const ap = $("ap");
  const AL = ap.getTotalLength();
  ap.style.strokeDasharray = AL;
  ["#ptr", "#cntWrap", "#badge", "#verdict", "#sortedTag", "#ignoredTag", "#phrase", "#arrow", "#t1", "#t2"].forEach((s) => document.querySelector(s).style.opacity = 0);
  function seek(t) {
    tl.seek(ms(t));
    $("count").textContent = Math.round(st.n);
    const items = Math.round(st.items), checks = Math.round(st.checks);
    $("vItems").textContent = items <= 1e3 ? "1,000 pages" : `${fmt(items)} items`;
    $("vChecks").textContent = fmt(checks);
    const a = outCubic(seg(t, E.notice + 0.3, E.notice + 1.3));
    $("arrow").style.opacity = t < E.ignored ? a : Math.max(0.25, 1 - seg(t, E.ignored, E.ignored + 0.5) * 0.75);
    ap.style.strokeDashoffset = (1 - a) * AL;
    $("ah").style.opacity = seg(t, E.notice + 1.1, E.notice + 1.3);
    sp.style.strokeDashoffset = (1 - inOutCubic(seg(t, E.threw, E.threw + 0.35))) * L;
    const c = st.cam;
    $("cam").style.transform = `translate(${-c * 58}px, ${-c * 60}px) scale(${1 + c * 0.06})`;
  }
  register(T.duration, seek);
  await document.fonts.ready;
  seek(0);
  return true;
})().catch((e) => String(e && e.stack || e));
/*! Bundled license information:

animejs/dist/modules/core/consts.js:
animejs/dist/modules/core/globals.js:
animejs/dist/modules/core/helpers.js:
animejs/dist/modules/core/transforms.js:
animejs/dist/modules/core/colors.js:
animejs/dist/modules/core/units.js:
animejs/dist/modules/core/values.js:
animejs/dist/modules/core/render.js:
animejs/dist/modules/core/targets.js:
animejs/dist/modules/core/styles.js:
animejs/dist/modules/core/clock.js:
  (**
   * Anime.js - core - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/adapters/registry.js:
  (**
   * Anime.js - adapters - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/animation/additive.js:
animejs/dist/modules/animation/composition.js:
animejs/dist/modules/animation/animation.js:
  (**
   * Anime.js - animation - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/engine/engine.js:
  (**
   * Anime.js - engine - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/timer/timer.js:
  (**
   * Anime.js - timer - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/easings/none.js:
animejs/dist/modules/easings/eases/parser.js:
  (**
   * Anime.js - easings - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/timeline/position.js:
animejs/dist/modules/timeline/composition.js:
animejs/dist/modules/timeline/timeline.js:
  (**
   * Anime.js - timeline - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/utils/random.js:
animejs/dist/modules/utils/stagger.js:
  (**
   * Anime.js - utils - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)

animejs/dist/modules/index.js:
  (**
   * Anime.js - ESM
   * @version v5.0.1
   * @license MIT
   * @copyright 2026 - Julian Garnier
   *)
*/
