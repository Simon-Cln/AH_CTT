// Couche de ressuage : la carte de réponse du détecteur, dessinée en WebGL par-dessus la pièce
// comme un contrôle par ressuage. Le trait d'analyse dépose un voile de révélateur blanc ;
// derrière lui, le rouge ressort là où le détecteur réagit, en taches qui s'étalent. Le champ
// est continu : en changeant le réglage, les taches grandissent ou se rétractent sans saut.
// Les taches sont un dessin des cases signalées ; la liste des zones, elle, est exacte.

import { type Heat, OFF } from "../geometry";

const VERTEX = `#version 300 es
in vec2 aPosition;
in vec2 aUv;
out vec2 vUv;
void main() {
  vUv = aUv;
  gl_Position = vec4(aPosition, 0.0, 1.0);
}`;

const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D uHeat;
uniform float uCut;      // seuil ; une valeur immense = rien n'est signalé
uniform float uTop;      // réponse la plus forte
uniform float uFloor;    // réponse la plus faible de la pièce
uniform float uMarks;    // opacité des taches (0 = surface nue)
uniform float uVeil;     // opacité du révélateur
uniform float uReveal;   // part de la pièce déjà dévoilée, le long de son grand axe
uniform float uSweep;    // position du trait d'analyse (négatif = pas de trait)
uniform float uSpan;     // largeur de la pièce à l'écran, en pixels
uniform vec2 uSize;      // colonnes, lignes
uniform float uSplit;    // rideau : à gauche de cette abscisse d'écran, pas de tache (négatif = aucun)
uniform vec3 uAccent;
uniform vec3 uDeep;
uniform vec3 uChalk;
in vec2 vUv;
out vec4 color;

float raw(ivec2 p) {
  return texelFetch(uHeat, clamp(p, ivec2(0), ivec2(uSize) - 1), 0).r;
}
// Hors pièce ou pas encore analysé : compte comme la réponse la plus faible.
float value(ivec2 p) {
  float v = raw(p);
  return v < ${(OFF / 2).toExponential(3)} ? uFloor : v;
}
float inPart(ivec2 p) {
  return raw(p) > ${(OFF / 2).toExponential(3)} ? 1.0 : 0.0;
}
float hash(vec2 p) {
  p = fract(p * vec2(123.34, 456.21));
  p += dot(p, p + 45.32);
  return fract(p.x * p.y);
}
float noise(vec2 p) {
  vec2 i = floor(p);
  vec2 f = fract(p);
  f = f * f * (3.0 - 2.0 * f);
  return mix(mix(hash(i), hash(i + vec2(1, 0)), f.x), mix(hash(i + vec2(0, 1)), hash(i + vec2(1, 1)), f.x), f.y);
}

void main() {
  vec2 cells = vUv * uSize;
  // Champ continu : la réponse interpolée entre les centres des cases. Au centre d'une case,
  // il vaut exactement sa réponse : une case signalée est toujours tachée, et la tache est
  // d'autant plus large que la réaction est forte ou que ses voisines réagissent aussi.
  vec2 g = cells - 0.5;
  ivec2 i = ivec2(floor(g));
  vec2 f = fract(g);
  f = f * f * (3.0 - 2.0 * f);
  float field = mix(mix(value(i), value(i + ivec2(1, 0)), f.x), mix(value(i + ivec2(0, 1)), value(i + ivec2(1, 1)), f.x), f.y);
  // Appartenance à la pièce, adoucie de la même façon : le révélateur n'a pas de bord en escalier.
  float solid = mix(mix(inPart(i), inPart(i + ivec2(1, 0)), f.x), mix(inPart(i + ivec2(0, 1)), inPart(i + ivec2(1, 1)), f.x), f.y);

  // Derrière le trait, le révélateur se dépose puis le rouge ressort peu à peu.
  float past = uSweep < 0.0 ? 1.0e6 : (uSweep - vUv.x) * uSpan; // pixels d'écran derrière le trait
  float shown = vUv.x > uReveal ? 0.0 : 1.0;
  float settled = clamp(past / 60.0, 0.0, 1.0) * shown;
  float bled = clamp(past / 220.0, 0.0, 1.0) * shown;

  float grain = noise(cells * 1.7) - 0.5;
  float fine = noise(cells * 7.0) - 0.5;
  float t = (field - uCut) / max(uTop - uCut, 0.001) + grain * 0.05 + fine * 0.02 - (1.0 - bled) * 0.5;
  float stain = smoothstep(-0.03, 0.03, t);
  float halo = smoothstep(-0.13, 0.0, t) * (1.0 - stain);
  float core = smoothstep(0.1, 0.65, t);

  float dev = uVeil * settled * solid * (0.9 + 0.2 * fine);
  vec4 c = vec4(uChalk * dev, dev);
  float a = uMarks * bled * solid * (stain * mix(0.5, 0.82, core) + halo * 0.2);
  if (uSplit >= 0.0 && gl_FragCoord.x < uSplit) a = 0.0;
  c = c * (1.0 - a) + vec4(mix(uAccent, uDeep, core) * a, a);
  if (uSweep >= 0.0) {
    float line = 1.0 - smoothstep(0.0, 1.2, abs(past));
    c = c * (1.0 - line) + vec4(uAccent * line, line);
  }
  color = c;
}`;

export type HeatUniforms = {
  cut: number | null;
  top: number;
  floor: number;
  marks: number;
  veil: number;
  reveal: number;
  sweep: number;
  split: number; // rideau de comparaison, en pixels CSS ; négatif = aucun
};

export type Corners = [number, number][]; // haut gauche, haut droit, bas gauche, bas droit (px CSS)

const NOTHING = 1e30;

export class HeatLayer {
  private gl: WebGL2RenderingContext;
  private program: WebGLProgram;
  private positions: WebGLBuffer;
  private texture: WebGLTexture | null = null;
  private uniforms: Record<string, WebGLUniformLocation | null> = {};
  private accent: [number, number, number] = [0.83, 0, 0.16];
  private deep: [number, number, number] = [0.5, 0, 0.1];
  private chalk: [number, number, number] = [0.95, 0.95, 0.93];
  private size: [number, number] = [1, 1];
  ready = false;

  constructor(private canvas: HTMLCanvasElement) {
    const gl = canvas.getContext("webgl2", { premultipliedAlpha: true, antialias: false });
    if (!gl) throw new Error("WebGL 2 n'est pas disponible dans ce navigateur.");
    this.gl = gl;
    this.program = this.link();
    gl.useProgram(this.program);
    for (const name of [
      "uHeat",
      "uCut",
      "uTop",
      "uFloor",
      "uMarks",
      "uVeil",
      "uReveal",
      "uSweep",
      "uSpan",
      "uSize",
      "uSplit",
      "uAccent",
      "uDeep",
      "uChalk",
    ]) {
      this.uniforms[name] = gl.getUniformLocation(this.program, name);
    }
    const vao = gl.createVertexArray();
    gl.bindVertexArray(vao);
    this.positions = gl.createBuffer()!;
    gl.bindBuffer(gl.ARRAY_BUFFER, this.positions);
    gl.bufferData(gl.ARRAY_BUFFER, 8 * 4, gl.DYNAMIC_DRAW);
    const position = gl.getAttribLocation(this.program, "aPosition");
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    const uvs = gl.createBuffer();
    gl.bindBuffer(gl.ARRAY_BUFFER, uvs);
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([0, 0, 1, 0, 0, 1, 1, 1]), gl.STATIC_DRAW);
    const uv = gl.getAttribLocation(this.program, "aUv");
    gl.enableVertexAttribArray(uv);
    gl.vertexAttribPointer(uv, 2, gl.FLOAT, false, 0, 0);
    gl.enable(gl.BLEND);
    gl.blendFunc(gl.ONE, gl.ONE_MINUS_SRC_ALPHA);
    gl.pixelStorei(gl.UNPACK_ALIGNMENT, 1);
  }

  private link(): WebGLProgram {
    const gl = this.gl;
    const compile = (type: number, source: string) => {
      const shader = gl.createShader(type)!;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        throw new Error(`Programme graphique invalide : ${gl.getShaderInfoLog(shader)}`);
      }
      return shader;
    };
    const program = gl.createProgram()!;
    gl.attachShader(program, compile(gl.VERTEX_SHADER, VERTEX));
    gl.attachShader(program, compile(gl.FRAGMENT_SHADER, FRAGMENT));
    gl.linkProgram(program);
    if (!gl.getProgramParameter(program, gl.LINK_STATUS)) {
      throw new Error(`Programme graphique invalide : ${gl.getProgramInfoLog(program)}`);
    }
    return program;
  }

  /** Couleurs lues dans les jetons de la page : le pénétrant, son cœur sombre, le révélateur. */
  setColors(accent: [number, number, number], deep: [number, number, number], chalk: [number, number, number]): void {
    this.accent = accent;
    this.deep = deep;
    this.chalk = chalk;
  }

  /** Charge toute la carte (une valeur par case). */
  setHeat(heat: Heat): void {
    const gl = this.gl;
    if (this.texture) gl.deleteTexture(this.texture);
    this.texture = gl.createTexture();
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.R32F, heat.cols, heat.rows, 0, gl.RED, gl.FLOAT, heat.values);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.NEAREST);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    this.size = [heat.cols, heat.rows];
    this.ready = true;
  }

  /** Met à jour un bloc de cases, au fil de l'analyse. */
  writeBlock(row: number, col: number, h: number, w: number, data: Float32Array): void {
    if (!this.texture) return;
    const gl = this.gl;
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.texSubImage2D(gl.TEXTURE_2D, 0, col, row, w, h, gl.RED, gl.FLOAT, data);
  }

  clear(): void {
    if (this.texture) this.gl.deleteTexture(this.texture);
    this.texture = null;
    this.ready = false;
    this.gl.clearColor(0, 0, 0, 0);
    this.gl.clear(this.gl.COLOR_BUFFER_BIT);
  }

  resize(width: number, height: number, ratio: number): void {
    const w = Math.round(width * ratio);
    const h = Math.round(height * ratio);
    if (this.canvas.width !== w || this.canvas.height !== h) {
      this.canvas.width = w;
      this.canvas.height = h;
    }
    this.gl.viewport(0, 0, w, h);
  }

  draw(corners: Corners, width: number, height: number, u: HeatUniforms): void {
    const gl = this.gl;
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (!this.texture) return;
    const clip = new Float32Array(8);
    corners.forEach(([x, y], k) => {
      clip[2 * k] = (x / width) * 2 - 1;
      clip[2 * k + 1] = 1 - (y / height) * 2;
    });
    gl.bindBuffer(gl.ARRAY_BUFFER, this.positions);
    gl.bufferSubData(gl.ARRAY_BUFFER, 0, clip);
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.uniform1i(this.uniforms.uHeat, 0);
    gl.uniform1f(this.uniforms.uCut, u.cut === null ? NOTHING : Number.isFinite(u.cut) ? u.cut : -NOTHING);
    gl.uniform1f(this.uniforms.uTop, u.top);
    gl.uniform1f(this.uniforms.uFloor, u.floor);
    gl.uniform2fv(this.uniforms.uSize, this.size);
    gl.uniform1f(this.uniforms.uSplit, u.split < 0 ? -1 : (u.split * this.canvas.width) / width);
    gl.uniform1f(this.uniforms.uMarks, u.marks);
    gl.uniform1f(this.uniforms.uVeil, u.veil);
    gl.uniform1f(this.uniforms.uReveal, u.reveal);
    gl.uniform1f(this.uniforms.uSweep, u.sweep);
    gl.uniform1f(this.uniforms.uSpan, Math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]));
    gl.uniform3fv(this.uniforms.uAccent, this.accent);
    gl.uniform3fv(this.uniforms.uDeep, this.deep);
    gl.uniform3fv(this.uniforms.uChalk, this.chalk);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
