var __create = Object.create;
var __defProp = Object.defineProperty;
var __getOwnPropDesc = Object.getOwnPropertyDescriptor;
var __getOwnPropNames = Object.getOwnPropertyNames;
var __getProtoOf = Object.getPrototypeOf;
var __hasOwnProp = Object.prototype.hasOwnProperty;
var __commonJS = (cb, mod) => function __require() {
  try {
    return mod || (0, cb[__getOwnPropNames(cb)[0]])((mod = { exports: {} }).exports, mod), mod.exports;
  } catch (e) {
    throw mod = 0, e;
  }
};
var __copyProps = (to, from, except, desc) => {
  if (from && typeof from === "object" || typeof from === "function") {
    for (let key of __getOwnPropNames(from))
      if (!__hasOwnProp.call(to, key) && key !== except)
        __defProp(to, key, { get: () => from[key], enumerable: !(desc = __getOwnPropDesc(from, key)) || desc.enumerable });
  }
  return to;
};
var __toESM = (mod, isNodeMode, target) => (target = mod != null ? __create(__getProtoOf(mod)) : {}, __copyProps(
  // If the importer is in node compatibility mode or this is not an ESM
  // file that has been converted to a CommonJS file using a Babel-
  // compatible transform (i.e. "__esModule" has not been set), then set
  // "default" to the CommonJS "module.exports" for node compatibility.
  isNodeMode || !mod || !mod.__esModule ? __defProp(target, "default", { value: mod, enumerable: true }) : target,
  mod
));

// node_modules/shifty/dist/shifty.js
var require_shifty = __commonJS({
  "node_modules/shifty/dist/shifty.js"(exports, module) {
    !(function(e, t) {
      "object" == typeof exports && "object" == typeof module ? module.exports = t() : "function" == typeof define && define.amd ? define("shifty", [], t) : "object" == typeof exports ? exports.shifty = t() : e.shifty = t();
    })(self, function() {
      return (function() {
        "use strict";
        var e = { 933: function(e2, t2, n2) {
          Object.defineProperty(t2, "__esModule", { value: true }), t2.setBezierFunction = t2.getCubicBezierTransition = void 0;
          const i = n2(55);
          t2.getCubicBezierTransition = (e3 = 0.25, t3 = 0.25, n3 = 0.75, i2 = 0.75) => (s) => (function(e4, t4, n4, i3, s2, r) {
            let a = 0, o = 0, u = 0, l = 0, c = 0, h = 0;
            const p = (e5) => ((a * e5 + o) * e5 + u) * e5, d = (e5) => (3 * a * e5 + 2 * o) * e5 + u, _ = (e5) => e5 >= 0 ? e5 : 0 - e5;
            return u = 3 * t4, o = 3 * (i3 - t4) - u, a = 1 - u - o, h = 3 * n4, c = 3 * (s2 - n4) - h, l = 1 - h - c, f = e4, g2 = ((e5) => 1 / (200 * e5))(r), ((e5) => ((l * e5 + c) * e5 + h) * e5)(((e5, t5) => {
              let n5, i4, s3, r2, a2, o2;
              for (s3 = e5, o2 = 0; o2 < 8; o2++) {
                if (r2 = p(s3) - e5, _(r2) < t5) return s3;
                if (a2 = d(s3), _(a2) < 1e-6) break;
                s3 -= r2 / a2;
              }
              if (n5 = 0, i4 = 1, s3 = e5, s3 < n5) return n5;
              if (s3 > i4) return i4;
              for (; n5 < i4; ) {
                if (r2 = p(s3), _(r2 - e5) < t5) return s3;
                e5 > r2 ? n5 = s3 : i4 = s3, s3 = 0.5 * (i4 - n5) + n5;
              }
              return s3;
            })(f, g2));
            var f, g2;
          })(s, e3, t3, n3, i2, 1), t2.setBezierFunction = (e3, n3, s, r, a) => {
            const o = (0, t2.getCubicBezierTransition)(n3, s, r, a);
            return o.displayName = e3, o.x1 = n3, o.y1 = s, o.x2 = r, o.y2 = a, i.Tweenable.easing[e3] = o;
          };
        }, 156: function(e2, t2, n2) {
          var i = this && this.__createBinding || (Object.create ? function(e3, t3, n3, i2) {
            void 0 === i2 && (i2 = n3);
            var s2 = Object.getOwnPropertyDescriptor(t3, n3);
            s2 && !("get" in s2 ? !t3.__esModule : s2.writable || s2.configurable) || (s2 = { enumerable: true, get: function() {
              return t3[n3];
            } }), Object.defineProperty(e3, i2, s2);
          } : function(e3, t3, n3, i2) {
            void 0 === i2 && (i2 = n3), e3[i2] = t3[n3];
          }), s = this && this.__exportStar || function(e3, t3) {
            for (var n3 in e3) "default" === n3 || Object.prototype.hasOwnProperty.call(t3, n3) || i(t3, e3, n3);
          };
          Object.defineProperty(t2, "__esModule", { value: true }), t2.VERSION = t2.standardEasingFunctions = t2.setBezierFunction = t2.Scene = t2.interpolate = t2.tween = t2.Tweenable = t2.shouldScheduleUpdate = t2.processTweens = void 0;
          const r = n2(55);
          Object.defineProperty(t2, "processTweens", { enumerable: true, get: function() {
            return r.processTweens;
          } }), Object.defineProperty(t2, "shouldScheduleUpdate", { enumerable: true, get: function() {
            return r.shouldScheduleUpdate;
          } }), Object.defineProperty(t2, "Tweenable", { enumerable: true, get: function() {
            return r.Tweenable;
          } }), Object.defineProperty(t2, "tween", { enumerable: true, get: function() {
            return r.tween;
          } });
          var a = n2(243);
          Object.defineProperty(t2, "interpolate", { enumerable: true, get: function() {
            return a.interpolate;
          } });
          var o = n2(612);
          Object.defineProperty(t2, "Scene", { enumerable: true, get: function() {
            return o.Scene;
          } });
          var u = n2(933);
          Object.defineProperty(t2, "setBezierFunction", { enumerable: true, get: function() {
            return u.setBezierFunction;
          } });
          var l = n2(809);
          Object.defineProperty(t2, "standardEasingFunctions", { enumerable: true, get: function() {
            return l.standardEasingFunctions;
          } }), s(n2(613), t2), t2.VERSION = String("3.0.9");
        }, 243: function(e2, t2, n2) {
          Object.defineProperty(t2, "__esModule", { value: true }), t2.interpolate = void 0;
          const i = n2(55), s = new i.Tweenable(), { filters: r } = i.Tweenable;
          t2.interpolate = (e3, t3, n3, a = i.Tweenable.easing.linear, o = 0) => {
            const u = Object.assign({}, e3), l = (0, i.composeEasingObject)(e3, a);
            s._filters.length = 0, s.setState({}), s._currentState = u, s._originalState = e3, s._targetState = t3, s._easing = l;
            for (const e4 in r) r[e4].doesApply(s) && s._filters.push(r[e4]);
            s._applyFilter("tweenCreated"), s._applyFilter("beforeTween");
            const c = (0, i.tweenProps)(n3, u, e3, t3, 1, o, l);
            return s._applyFilter("afterTween"), c;
          };
        }, 612: function(e2, t2) {
          Object.defineProperty(t2, "__esModule", { value: true }), t2.Scene = void 0, t2.Scene = class {
            constructor(...e3) {
              this._tweenables = [], e3.forEach(this.add.bind(this));
            }
            get tweenables() {
              return [...this._tweenables];
            }
            get promises() {
              return this._tweenables.map((e3) => e3.then());
            }
            add(e3) {
              return this._tweenables.push(e3), e3;
            }
            remove(e3) {
              const t3 = this._tweenables.indexOf(e3);
              return t3 > -1 && this._tweenables.splice(t3, 1), e3;
            }
            empty() {
              return this.tweenables.map(this.remove.bind(this));
            }
            get isPlaying() {
              return this._tweenables.some(({ isPlaying: e3 }) => e3);
            }
            tween() {
              return this._tweenables.forEach((e3) => e3.tween()), this;
            }
            pause() {
              return this._tweenables.forEach((e3) => e3.pause()), this;
            }
            resume() {
              return this._tweenables.filter(({ hasEnded: e3 }) => !e3).forEach((e3) => e3.resume()), this;
            }
            stop(e3) {
              return this._tweenables.forEach((t3) => t3.stop(e3)), this;
            }
          };
        }, 809: function(e2, t2) {
          Object.defineProperty(t2, "__esModule", { value: true }), t2.standardEasingFunctions = void 0, t2.standardEasingFunctions = Object.freeze({ linear: (e3) => e3, easeInQuad: (e3) => Math.pow(e3, 2), easeOutQuad: (e3) => -(Math.pow(e3 - 1, 2) - 1), easeInOutQuad: (e3) => (e3 /= 0.5) < 1 ? 0.5 * Math.pow(e3, 2) : -0.5 * ((e3 -= 2) * e3 - 2), easeInCubic: (e3) => Math.pow(e3, 3), easeOutCubic: (e3) => Math.pow(e3 - 1, 3) + 1, easeInOutCubic: (e3) => (e3 /= 0.5) < 1 ? 0.5 * Math.pow(e3, 3) : 0.5 * (Math.pow(e3 - 2, 3) + 2), easeInQuart: (e3) => Math.pow(e3, 4), easeOutQuart: (e3) => -(Math.pow(e3 - 1, 4) - 1), easeInOutQuart: (e3) => (e3 /= 0.5) < 1 ? 0.5 * Math.pow(e3, 4) : -0.5 * ((e3 -= 2) * Math.pow(e3, 3) - 2), easeInQuint: (e3) => Math.pow(e3, 5), easeOutQuint: (e3) => Math.pow(e3 - 1, 5) + 1, easeInOutQuint: (e3) => (e3 /= 0.5) < 1 ? 0.5 * Math.pow(e3, 5) : 0.5 * (Math.pow(e3 - 2, 5) + 2), easeInSine: (e3) => 1 - Math.cos(e3 * (Math.PI / 2)), easeOutSine: (e3) => Math.sin(e3 * (Math.PI / 2)), easeInOutSine: (e3) => -0.5 * (Math.cos(Math.PI * e3) - 1), easeInExpo: (e3) => 0 === e3 ? 0 : Math.pow(2, 10 * (e3 - 1)), easeOutExpo: (e3) => 1 === e3 ? 1 : 1 - Math.pow(2, -10 * e3), easeInOutExpo: (e3) => 0 === e3 ? 0 : 1 === e3 ? 1 : (e3 /= 0.5) < 1 ? 0.5 * Math.pow(2, 10 * (e3 - 1)) : 0.5 * (2 - Math.pow(2, -10 * --e3)), easeInCirc: (e3) => -(Math.sqrt(1 - e3 * e3) - 1), easeOutCirc: (e3) => Math.sqrt(1 - Math.pow(e3 - 1, 2)), easeInOutCirc: (e3) => (e3 /= 0.5) < 1 ? -0.5 * (Math.sqrt(1 - e3 * e3) - 1) : 0.5 * (Math.sqrt(1 - (e3 -= 2) * e3) + 1), easeOutBounce: (e3) => e3 < 1 / 2.75 ? 7.5625 * e3 * e3 : e3 < 2 / 2.75 ? 7.5625 * (e3 -= 1.5 / 2.75) * e3 + 0.75 : e3 < 2.5 / 2.75 ? 7.5625 * (e3 -= 2.25 / 2.75) * e3 + 0.9375 : 7.5625 * (e3 -= 2.625 / 2.75) * e3 + 0.984375, easeInBack: (e3) => {
            const t3 = 1.70158;
            return e3 * e3 * ((t3 + 1) * e3 - t3);
          }, easeOutBack: (e3) => {
            const t3 = 1.70158;
            return (e3 -= 1) * e3 * ((t3 + 1) * e3 + t3) + 1;
          }, easeInOutBack: (e3) => {
            let t3 = 1.70158;
            return (e3 /= 0.5) < 1 ? e3 * e3 * ((1 + (t3 *= 1.525)) * e3 - t3) * 0.5 : 0.5 * ((e3 -= 2) * e3 * ((1 + (t3 *= 1.525)) * e3 + t3) + 2);
          }, elastic: (e3) => -1 * Math.pow(4, -8 * e3) * Math.sin((6 * e3 - 1) * (2 * Math.PI) / 2) + 1, swingFromTo: (e3) => {
            let t3 = 1.70158;
            return (e3 /= 0.5) < 1 ? e3 * e3 * ((1 + (t3 *= 1.525)) * e3 - t3) * 0.5 : 0.5 * ((e3 -= 2) * e3 * ((1 + (t3 *= 1.525)) * e3 + t3) + 2);
          }, swingFrom: (e3) => {
            const t3 = 1.70158;
            return e3 * e3 * ((t3 + 1) * e3 - t3);
          }, swingTo: (e3) => {
            const t3 = 1.70158;
            return (e3 -= 1) * e3 * ((t3 + 1) * e3 + t3) + 1;
          }, bounce: (e3) => e3 < 1 / 2.75 ? 7.5625 * e3 * e3 : e3 < 2 / 2.75 ? 7.5625 * (e3 -= 1.5 / 2.75) * e3 + 0.75 : e3 < 2.5 / 2.75 ? 7.5625 * (e3 -= 2.25 / 2.75) * e3 + 0.9375 : 7.5625 * (e3 -= 2.625 / 2.75) * e3 + 0.984375, bouncePast: (e3) => e3 < 1 / 2.75 ? 7.5625 * e3 * e3 : e3 < 2 / 2.75 ? 2 - (7.5625 * (e3 -= 1.5 / 2.75) * e3 + 0.75) : e3 < 2.5 / 2.75 ? 2 - (7.5625 * (e3 -= 2.25 / 2.75) * e3 + 0.9375) : 2 - (7.5625 * (e3 -= 2.625 / 2.75) * e3 + 0.984375), easeFromTo: (e3) => (e3 /= 0.5) < 1 ? 0.5 * Math.pow(e3, 4) : -0.5 * ((e3 -= 2) * Math.pow(e3, 3) - 2), easeFrom: (e3) => Math.pow(e3, 4), easeTo: (e3) => Math.pow(e3, 0.25) });
        }, 525: function(e2, t2, n2) {
          Object.defineProperty(t2, "__esModule", { value: true }), t2.afterTween = t2.beforeTween = t2.tweenCreated = t2.doesApply = void 0;
          const i = n2(613), s = /(\d|-|\.)/, r = /([^\-0-9.]+)/g, a = /[0-9.-]+/g, o = (() => {
            const e3 = a.source, t3 = /,\s*/.source;
            return new RegExp(`rgba?\\(${e3}${t3}${e3}${t3}${e3}(${t3}${e3})?\\)`, "g");
          })(), u = /^.*\(/, l = /#([0-9]|[a-f]){3,6}/gi, c = "VAL", h = (e3, t3) => e3.map((e4, n3) => `_${t3}_${n3}`), p = (e3) => {
            let t3 = e3.match(r);
            return t3 ? (1 === t3.length || e3.charAt(0).match(s)) && t3.unshift("") : t3 = ["", ""], t3.join(c);
          };
          function d(e3) {
            return parseInt(e3, 16);
          }
          const _ = (e3) => `rgb(${((e4) => {
            if (3 === (e4 = e4.replace(/#/, "")).length) {
              const [t3, n3, i2] = e4.split("");
              e4 = t3 + t3 + n3 + n3 + i2 + i2;
            }
            return [d(e4.substring(0, 2)), d(e4.substring(2, 4)), d(e4.substring(4, 6))];
          })(e3).join(",")})`, f = (e3, t3, n3) => {
            const i2 = t3.match(e3);
            let s2 = t3.replace(e3, c);
            return i2 && i2.forEach((e4) => s2 = s2.replace(c, n3(e4))), s2;
          }, g2 = (e3) => f(l, e3, _), w = (e3) => {
            for (const t3 in e3) {
              const n3 = e3[t3];
              "string" == typeof n3 && n3.match(l) && (e3[t3] = g2(n3));
            }
          }, m = (e3) => {
            var t3, n3;
            const i2 = null !== (t3 = e3.match(a)) && void 0 !== t3 ? t3 : [], s2 = i2.slice(0, 3).map((e4) => Math.floor(Number(e4))), r2 = null === (n3 = e3.match(u)) || void 0 === n3 ? void 0 : n3[0];
            if (3 === i2.length) return `${r2}${s2.join(",")})`;
            if (4 === i2.length) return `${r2}${s2.join(",")},${i2[3]})`;
            throw new Error(`Invalid rgbChunk: ${e3}`);
          }, b = (e3) => f(o, e3, m), y = (e3) => {
            var t3;
            return null !== (t3 = e3.match(a)) && void 0 !== t3 ? t3 : [];
          }, v = (e3, t3) => {
            const n3 = {};
            return t3.forEach((t4) => {
              n3[t4] = e3[t4], delete e3[t4];
            }), n3;
          }, S = (e3, t3) => t3.map((t4) => Number(e3[t4])), O = (e3, t3) => (t3.forEach((t4) => e3 = e3.replace(c, String(+t4.toFixed(4)))), e3);
          t2.doesApply = (e3) => {
            for (const t3 in e3._currentState) if ("string" == typeof e3._currentState[t3]) return true;
            return false;
          }, t2.tweenCreated = function(e3) {
            const { _currentState: t3, _originalState: n3, _targetState: i2 } = e3;
            [t3, n3, i2].forEach(w), e3._tokenData = ((e4) => {
              var t4;
              const n4 = {};
              for (const i3 in e4) {
                const s2 = e4[i3];
                "string" == typeof s2 && (n4[i3] = { formatString: p(s2), chunkNames: h(null === (t4 = y(s2)) || void 0 === t4 ? void 0 : t4.map(Number), i3) });
              }
              return n4;
            })(t3);
          }, t2.beforeTween = function(e3) {
            const { _currentState: t3, _originalState: n3, _targetState: s2, _easing: r2, _tokenData: a2 } = e3;
            "function" != typeof r2 && a2 && ((e4, t4) => {
              var n4;
              for (const s3 in t4) {
                const { chunkNames: r3 } = t4[s3], a3 = e4[s3];
                if ("string" == typeof a3) {
                  const t5 = a3.split(" "), s4 = t5[t5.length - 1];
                  for (let a4 = 0; a4 < r3.length; a4++) {
                    const o2 = r3[a4], u2 = null !== (n4 = t5[a4]) && void 0 !== n4 ? n4 : s4;
                    (0, i.isEasingKey)(u2) && (e4[o2] = u2);
                  }
                } else r3.forEach((t5) => e4[t5] = a3);
                delete e4[s3];
              }
            })(r2, a2), [t3, n3, s2].forEach((e4) => ((e5, t4) => {
              for (const n4 in t4) y(String(e5[n4])).forEach((i2, s3) => e5[t4[n4].chunkNames[s3]] = +i2), delete e5[n4];
            })(e4, null != a2 ? a2 : {}));
          }, t2.afterTween = function(e3) {
            const { _currentState: t3, _originalState: n3, _targetState: i2, _easing: s2, _tokenData: r2 } = e3;
            [t3, n3, i2].forEach((e4) => ((e5, t4) => {
              for (const n4 in t4) {
                const { chunkNames: i3, formatString: s3 } = t4[n4], r3 = O(s3, S(v(e5, i3), i3));
                e5[n4] = b(r3);
              }
            })(e4, null != r2 ? r2 : {})), "function" != typeof s2 && r2 && ((e4, t4) => {
              for (const n4 in t4) {
                const { chunkNames: i3 } = t4[n4], s3 = e4[i3[0]];
                e4[n4] = "string" == typeof s3 ? i3.map((t5) => {
                  const n5 = e4[t5];
                  return delete e4[t5], n5;
                }).join(" ") : s3;
              }
            })(s2, r2);
          };
        }, 55: function(e2, t2, n2) {
          var i, s = this && this.__createBinding || (Object.create ? function(e3, t3, n3, i2) {
            void 0 === i2 && (i2 = n3);
            var s2 = Object.getOwnPropertyDescriptor(t3, n3);
            s2 && !("get" in s2 ? !t3.__esModule : s2.writable || s2.configurable) || (s2 = { enumerable: true, get: function() {
              return t3[n3];
            } }), Object.defineProperty(e3, i2, s2);
          } : function(e3, t3, n3, i2) {
            void 0 === i2 && (i2 = n3), e3[i2] = t3[n3];
          }), r = this && this.__setModuleDefault || (Object.create ? function(e3, t3) {
            Object.defineProperty(e3, "default", { enumerable: true, value: t3 });
          } : function(e3, t3) {
            e3.default = t3;
          }), a = this && this.__importStar || function(e3) {
            if (e3 && e3.__esModule) return e3;
            var t3 = {};
            if (null != e3) for (var n3 in e3) "default" !== n3 && Object.prototype.hasOwnProperty.call(e3, n3) && s(t3, e3, n3);
            return r(t3, e3), t3;
          };
          Object.defineProperty(t2, "__esModule", { value: true }), t2.shouldScheduleUpdate = t2.tween = t2.Tweenable = t2.composeEasingObject = t2.scheduleUpdate = t2.processTweens = t2.tweenProps = t2.getListTail = t2.getListHead = t2.resetList = void 0;
          const o = n2(809), u = n2(933), l = n2(613), c = a(n2(525)), h = "linear", p = 1e3 / 60, d = "undefined" != typeof window ? window : n2.g, _ = "afterTween", f = "beforeTween", g2 = "string", w = "function";
          let m = d.requestAnimationFrame;
          m || (m = "undefined" == typeof window ? setTimeout : window.webkitRequestAnimationFrame || window.oRequestAnimationFrame || window.msRequestAnimationFrame || window.mozCancelRequestAnimationFrame && window.mozRequestAnimationFrame || setTimeout);
          const b = () => {
          };
          let y = null, v = null;
          t2.resetList = () => {
            y = v = null;
          }, t2.getListHead = () => y, t2.getListTail = () => v, t2.tweenProps = (e3, t3, n3, i2, s2, r2, a2) => {
            var u2;
            let l2, c2 = 0;
            const h2 = e3 < r2 ? 0 : (e3 - r2) / s2;
            let p2;
            for (const e4 in t3) {
              if (typeof a2 === w) p2 = a2;
              else {
                const t4 = a2[e4];
                p2 = typeof t4 === w ? t4 : null !== (u2 = E.easing[t4]) && void 0 !== u2 ? u2 : o.standardEasingFunctions.linear;
              }
              c2 = p2(h2), l2 = n3[e4], t3[e4] = l2 + (i2[e4] - l2) * c2;
            }
            return t3;
          };
          const S = (e3, n3) => {
            var i2;
            let s2 = null !== (i2 = e3._timestamp) && void 0 !== i2 ? i2 : 0;
            const r2 = e3._currentState, a2 = e3._delay;
            if (n3 < s2 + a2) return;
            let o2 = e3._duration;
            const u2 = e3._targetState, l2 = s2 + a2 + o2;
            let c2 = n3 > l2 ? l2 : n3;
            e3._hasEnded = c2 >= l2;
            const h2 = o2 - (l2 - c2);
            if (e3._hasEnded) return e3._render(u2, h2, e3._data), e3.stop(true);
            e3._applyFilter(f), c2 < s2 + a2 ? s2 = o2 = c2 = 1 : s2 += a2, (0, t2.tweenProps)(c2, r2, e3._originalState, u2, o2, s2, e3._easing), e3._applyFilter(_), e3._render(r2, h2, e3._data);
          };
          t2.processTweens = () => {
            let e3;
            const t3 = E.now();
            let n3 = y;
            for (; n3; ) e3 = n3._next, S(n3, t3), n3 = e3;
          };
          const { now: O } = Date;
          let j, M = false;
          t2.scheduleUpdate = () => {
            j = O(), M && m.call(d, t2.scheduleUpdate, p), (0, t2.processTweens)();
          }, t2.composeEasingObject = (e3, t3 = h, n3 = {}) => {
            if (typeof t3 === g2 && (0, l.isEasingKey)(t3)) return E.easing[t3];
            if (Array.isArray(t3)) return (0, u.getCubicBezierTransition)(...t3);
            if ("object" == typeof n3) if (typeof t3 === g2 || typeof t3 === w) for (const i2 in e3) n3[i2] = t3;
            else for (const i2 in e3) n3[i2] = t3[i2] || h;
            return n3;
          };
          const P = /* @__PURE__ */ (() => {
            let e3, t3;
            return (n3) => {
              e3 = null, t3 = null, n3 === y ? (y = n3._next, y ? y._previous = null : v = null) : n3 === v ? (v = n3._previous, v ? v._next = null : y = null) : (e3 = n3._previous, t3 = n3._next, e3 && (e3._next = t3), t3 && (t3._previous = e3)), n3._previous = n3._next = null;
            };
          })(), T = typeof Promise === w ? Promise : null;
          class E {
            constructor(e3 = {}, t3) {
              this[i] = "Promise", this._next = null, this._previous = null, this._config = {}, this._data = {}, this._delay = 0, this._duration = 500, this._filters = [], this._timestamp = null, this._hasEnded = false, this._resolve = null, this._reject = null, this._originalState = {}, this._targetState = {}, this._start = b, this._render = b, this._promiseCtor = T, this._promise = null, this._isPlaying = false, this._pausedAtTime = null, this._easing = {}, this._currentState = e3 || {}, t3 && this.setConfig(t3);
            }
            _applyFilter(e3) {
              var t3;
              for (let n3 = this._filters.length; n3 > 0; n3--) {
                const i2 = this._filters[n3 - n3];
                null === (t3 = i2[e3]) || void 0 === t3 || t3.call(i2, this);
              }
            }
            tween(e3) {
              return this._isPlaying && this.stop(), !e3 && this._config || this.setConfig(e3), this._pausedAtTime = null, this._timestamp = E.now(), this._start(this.state, this._data), this._delay && this._render(this._currentState, 0, this._data), this._resume(this._timestamp);
            }
            setConfig(e3 = {}) {
              var n3;
              const { _config: i2 } = this;
              let s2;
              for (s2 in e3) i2[s2] = e3[s2];
              const { promise: r2 = this._promiseCtor, start: a2 = b, finish: o2, render: u2 = b } = i2;
              this._data = i2.data || this._data, this._isPlaying = false, this._pausedAtTime = null, this._delay = e3.delay || 0, this._start = a2, this._render = u2, this._duration = i2.duration || 500, this._promiseCtor = r2, o2 && (this._resolve = o2);
              const { from: l2, to: c2 = {} } = e3, { _currentState: h2, _originalState: p2, _targetState: d2 } = this;
              for (const e4 in l2) h2[e4] = l2[e4];
              let _2 = false;
              for (const e4 in h2) {
                const t3 = h2[e4];
                _2 || typeof t3 !== g2 || (_2 = true), p2[e4] = t3, d2[e4] = null !== (n3 = c2[e4]) && void 0 !== n3 ? n3 : t3;
              }
              if (this._easing = (0, t2.composeEasingObject)(this._currentState, i2.easing, this._easing), this._filters.length = 0, _2) {
                for (const e4 in E.filters) E.filters[e4].doesApply(this) && this._filters.push(E.filters[e4]);
                this._applyFilter("tweenCreated");
              }
              return this;
            }
            then(e3, t3) {
              if (!this._promiseCtor) throw new Error("Promise implementation is unavailable");
              return this._promise = new this._promiseCtor((e4, t4) => {
                this._resolve = e4, this._reject = t4;
              }), this._promise.then(e3, t3);
            }
            catch(e3) {
              return this.then().catch(e3);
            }
            finally(e3) {
              return this.then().finally(e3);
            }
            get state() {
              return Object.assign({}, this._currentState);
            }
            setState(e3) {
              this._currentState = e3;
            }
            pause() {
              return this._isPlaying ? (this._pausedAtTime = E.now(), this._isPlaying = false, P(this), this) : this;
            }
            resume() {
              return this._resume();
            }
            _resume(e3 = E.now()) {
              if (null === this._timestamp) return this.tween();
              if (this._isPlaying && this._promise) return this;
              this._pausedAtTime && (this._timestamp += e3 - this._pausedAtTime, this._pausedAtTime = null), this._isPlaying = true;
              const n3 = Boolean(y);
              return null === y ? (y = this, v = this) : (this._previous = v, v && (v._next = this), v = this), n3 || (0, t2.shouldScheduleUpdate)(true), this;
            }
            seek(e3) {
              var t3;
              e3 = Math.max(e3, 0);
              const n3 = E.now();
              return (null !== (t3 = this._timestamp) && void 0 !== t3 ? t3 : 0) + e3 === 0 || (this._timestamp = n3 - e3, S(this, n3)), this;
            }
            stop(e3 = false) {
              var n3;
              return this._isPlaying ? (this._isPlaying = false, P(this), e3 && (this._applyFilter(f), (0, t2.tweenProps)(1, this._currentState, this._originalState, this._targetState, 1, 0, this._easing), this._applyFilter(_), this._applyFilter("afterTweenEnd")), null === (n3 = this._resolve) || void 0 === n3 || n3.call(this, { data: this._data, state: this._currentState, tweenable: this }), this._resolve = null, this._reject = null, this) : this;
            }
            cancel(e3 = false) {
              var t3;
              const { _currentState: n3, _data: i2, _isPlaying: s2 } = this;
              return s2 ? (null === (t3 = this._reject) || void 0 === t3 || t3.call(this, { data: i2, state: n3, tweenable: this }), this._resolve = null, this._reject = null, this.stop(e3)) : this;
            }
            get isPlaying() {
              return this._isPlaying;
            }
            get hasEnded() {
              return this._hasEnded;
            }
            data(e3 = null) {
              return e3 && (this._data = Object.assign({}, e3)), this._data;
            }
            dispose() {
              for (const e3 in this) delete this[e3];
            }
          }
          t2.Tweenable = E, i = Symbol.toStringTag, E.now = () => (M || (j = O()), j), E.setScheduleFunction = (e3) => m = e3, E.filters = { token: c }, E.easing = Object.create(o.standardEasingFunctions), t2.tween = function(e3 = {}) {
            return new E({}, {}).tween(e3);
          }, t2.shouldScheduleUpdate = (e3) => {
            e3 && M || (M = e3, e3 && (0, t2.scheduleUpdate)());
          };
        }, 613: function(e2, t2, n2) {
          Object.defineProperty(t2, "__esModule", { value: true }), t2.isEasingKey = void 0;
          const i = n2(55);
          t2.isEasingKey = (e3) => e3 in i.Tweenable.easing;
        } }, t = {};
        function n(i) {
          var s = t[i];
          if (void 0 !== s) return s.exports;
          var r = t[i] = { exports: {} };
          return e[i].call(r.exports, r, r.exports, n), r.exports;
        }
        return n.g = (function() {
          if ("object" == typeof globalThis) return globalThis;
          try {
            return this || new Function("return this")();
          } catch (e2) {
            if ("object" == typeof window) return window;
          }
        })(), n(156);
      })();
    });
  }
});

// catalogue/shifty/scene.src.js
var import_shifty = __toESM(require_shifty(), 1);
var stage = document.getElementById("stage");
stage.innerHTML = `
<div style="position:absolute;left:120px;top:100px;font:800 64px Inter;letter-spacing:-.02em">Double the data, <span style="color:var(--low)">add one step</span></div>
<div style="position:absolute;left:160px;top:330px;font:600 40px Inter;color:var(--ink2)">items in the list</div>
<div id="n" class="tnum" style="position:absolute;left:160px;top:390px;font:800 112px Inter">1,000</div>
<div style="position:absolute;left:160px;top:640px;font:600 40px Inter;color:var(--ink2)">steps to find any one</div>
<div id="s" class="tnum" style="position:absolute;left:160px;top:690px;font:800 150px Inter;color:var(--low)">10</div>
<svg id="g" width="700" height="520" style="position:absolute;left:1120px;top:330px"></svg>`;
var g = document.getElementById("g");
var fmt = (x) => Math.round(x).toLocaleString("en-US");
function draw(e) {
  const pts = [];
  for (let k = 3; k <= e + 1e-9; k += 0.05) pts.push([(k - 3) / 6 * 640 + 30, 480 - (k * Math.log2(10) - 9) / 21 * 420]);
  g.innerHTML = `<line x1="30" y1="480" x2="690" y2="480" stroke="#1B1F2A" stroke-width="4"/><line x1="30" y1="480" x2="30" y2="30" stroke="#1B1F2A" stroke-width="4"/>
  <polyline points="${pts.map((p) => p.join(",")).join(" ")}" fill="none" stroke="#3B82F6" stroke-width="10" stroke-linecap="round"/>
  ${pts.length ? `<circle cx="${pts[pts.length - 1][0]}" cy="${pts[pts.length - 1][1]}" r="16" fill="#3B82F6"/>` : ""}
  <text x="360" y="515" font-family="Inter" font-size="26" fill="#4A5262" text-anchor="middle">items, each tick x10</text>`;
}
function seek(t) {
  const pos = Math.max(0, Math.min(1, (t - 0.8) / 6));
  const e = (0, import_shifty.interpolate)({ e: 3 }, { e: 9 }, pos, "easeInOutSine").e, n = Math.pow(10, e);
  document.getElementById("n").textContent = fmt(n);
  document.getElementById("s").textContent = Math.round(Math.log2(n));
  draw(e);
}
window.studio = { duration: 8, fps: 30, seek };
window.studioReady = document.fonts.ready.then(() => true);
/*! Bundled license information:

shifty/dist/shifty.js:
  (*! For license information please see shifty.js.LICENSE.txt *)
*/
