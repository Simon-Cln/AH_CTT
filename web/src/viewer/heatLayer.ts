// Couche des réactions : la carte de réponse du détecteur, dessinée en WebGL par-dessus la pièce.
// Une case est allumée si sa réponse dépasse le seuil ; ce qui n'est pas encore analysé reste
// sous un voile ; un trait marque l'endroit où en est l'analyse.

import { type Heat, OFF, TODO } from "../geometry";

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
uniform float uTop;      // réponse la plus forte, pour doser l'intensité
uniform float uMarks;    // opacité des marques (0 = surface nue)
uniform float uVeil;     // opacité du voile sur ce qui n'est pas encore analysé
uniform float uReveal;   // part de la pièce déjà dévoilée, le long de son grand axe
uniform float uSweep;    // position du trait d'analyse (négatif = pas de trait)
uniform float uSpan;     // largeur de la pièce à l'écran, en pixels
uniform vec3 uAccent;
uniform vec3 uGround;
in vec2 vUv;
out vec4 color;
void main() {
  float v = texture(uHeat, vUv).r;
  // Derrière le trait, une case sans réponse est du fond déjà parcouru, pas une case en attente.
  bool waiting = v < ${(TODO / 2 + OFF / 2).toExponential(3)} && (uSweep < 0.0 || vUv.x > uSweep);
  bool hidden = waiting || vUv.x > uReveal;
  bool part = v > ${(OFF / 2).toExponential(3)};
  vec4 c = vec4(0.0);
  if (hidden) {
    c = vec4(uGround, 1.0) * uVeil;
  } else if (part && v > uCut) {
    float strength = clamp((v - uCut) / max(uTop - uCut, 0.001), 0.0, 1.0);
    float a = uMarks * mix(0.3, 0.7, strength); // la surface reste lisible sous la marque
    c = vec4(uAccent * a, a);
  }
  if (uSweep >= 0.0) {
    float d = (vUv.x - uSweep) * uSpan;               // distance au trait, en pixels d'écran
    float line = 1.0 - smoothstep(0.0, 1.4, abs(d));
    float trail = d < 0.0 ? exp(d / 70.0) * 0.22 : 0.0; // sillage derrière le trait
    float a = clamp(line + trail, 0.0, 1.0);
    c = c * (1.0 - a) + vec4(uAccent * a, a);
  }
  color = c;
}`;

export type HeatUniforms = {
  cut: number | null;
  top: number;
  marks: number;
  veil: number;
  reveal: number;
  sweep: number;
};

export type Corners = [number, number][]; // haut gauche, haut droit, bas gauche, bas droit (px CSS)

const NOTHING = 1e30;

export class HeatLayer {
  private gl: WebGL2RenderingContext;
  private program: WebGLProgram;
  private positions: WebGLBuffer;
  private texture: WebGLTexture | null = null;
  private uniforms: Record<string, WebGLUniformLocation | null> = {};
  private accent: [number, number, number] = [0.85, 0.28, 0.06];
  private ground: [number, number, number] = [0.93, 0.93, 0.92];
  ready = false;

  constructor(private canvas: HTMLCanvasElement) {
    const gl = canvas.getContext("webgl2", { premultipliedAlpha: true, antialias: false });
    if (!gl) throw new Error("WebGL 2 n'est pas disponible dans ce navigateur.");
    this.gl = gl;
    this.program = this.link();
    gl.useProgram(this.program);
    for (const name of ["uHeat", "uCut", "uTop", "uMarks", "uVeil", "uReveal", "uSweep", "uSpan", "uAccent", "uGround"]) {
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

  /** Couleurs lues dans les jetons de la page : l'accent et le fond. */
  setColors(accent: [number, number, number], ground: [number, number, number]): void {
    this.accent = accent;
    this.ground = ground;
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
    gl.uniform1f(this.uniforms.uMarks, u.marks);
    gl.uniform1f(this.uniforms.uVeil, u.veil);
    gl.uniform1f(this.uniforms.uReveal, u.reveal);
    gl.uniform1f(this.uniforms.uSweep, u.sweep);
    gl.uniform1f(this.uniforms.uSpan, Math.hypot(corners[1][0] - corners[0][0], corners[1][1] - corners[0][1]));
    gl.uniform3fv(this.uniforms.uAccent, this.accent);
    gl.uniform3fv(this.uniforms.uGround, this.ground);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
