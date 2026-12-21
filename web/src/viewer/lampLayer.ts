// Lampe rasante : le geste de l'inspecteur qui incline sa lampe pour faire ressortir le relief.
// Autour du curseur, la surface est rééclairée depuis le curseur : les creux et les bosses de
// l'image s'ombrent selon leur orientation. Le reste de la pièce s'assombrit un peu.

const VERTEX = `#version 300 es
in vec2 aPosition;
out vec2 vUv;
void main() {
  vUv = vec2(aPosition.x * 0.5 + 0.5, 0.5 - aPosition.y * 0.5); // origine en haut à gauche
  gl_Position = vec4(aPosition, 0.0, 1.0);
}`;

const FRAGMENT = `#version 300 es
precision highp float;
uniform sampler2D uScene; // la pièce telle qu'elle est à l'écran
uniform vec2 uRes;        // taille de l'écran, en pixels de l'appareil
uniform vec2 uLamp;       // position de la lampe
uniform float uRadius;
uniform float uPower;     // 0 éteinte, 1 allumée
in vec2 vUv;
out vec4 color;
float lum(vec2 uv) {
  return texture(uScene, uv).r;
}
void main() {
  vec2 d = vUv * uRes - uLamp;
  float dist = length(d);
  float inside = 1.0 - smoothstep(uRadius * 0.5, uRadius, dist);
  vec4 scene = texture(uScene, vUv);
  vec2 o = 1.6 / uRes;
  vec2 slope = vec2(lum(vUv + vec2(o.x, 0.0)) - lum(vUv - vec2(o.x, 0.0)), lum(vUv + vec2(0.0, o.y)) - lum(vUv - vec2(0.0, o.y)));
  vec2 ray = dist > 1.0 ? d / dist : vec2(0.0); // la lumière part du curseur
  float relief = dot(slope, ray) * 7.0;
  float lit = clamp((scene.r - 0.5) * 1.3 + 0.56 + relief, 0.0, 1.0);
  float a = inside * scene.a * uPower;
  float dim = (1.0 - inside) * 0.34 * uPower; // hors du faisceau, la pièce s'assombrit
  color = vec4(vec3(lit) * a, a + dim * (1.0 - a));
}`;

export class LampLayer {
  private gl: WebGL2RenderingContext;
  private texture: WebGLTexture;
  private uniforms: Record<string, WebGLUniformLocation | null> = {};

  constructor(private canvas: HTMLCanvasElement) {
    const gl = canvas.getContext("webgl2", { premultipliedAlpha: true, antialias: false });
    if (!gl) throw new Error("WebGL 2 n'est pas disponible dans ce navigateur.");
    this.gl = gl;
    const program = gl.createProgram()!;
    for (const [type, source] of [
      [gl.VERTEX_SHADER, VERTEX],
      [gl.FRAGMENT_SHADER, FRAGMENT],
    ] as const) {
      const shader = gl.createShader(type)!;
      gl.shaderSource(shader, source);
      gl.compileShader(shader);
      if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) {
        throw new Error(`Programme graphique invalide : ${gl.getShaderInfoLog(shader)}`);
      }
      gl.attachShader(program, shader);
    }
    gl.linkProgram(program);
    gl.useProgram(program);
    for (const name of ["uScene", "uRes", "uLamp", "uRadius", "uPower"]) {
      this.uniforms[name] = gl.getUniformLocation(program, name);
    }
    gl.bindVertexArray(gl.createVertexArray());
    gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
    gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 1, -1, -1, 1, 1, 1]), gl.STATIC_DRAW);
    const position = gl.getAttribLocation(program, "aPosition");
    gl.enableVertexAttribArray(position);
    gl.vertexAttribPointer(position, 2, gl.FLOAT, false, 0, 0);
    this.texture = gl.createTexture()!;
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MIN_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_MAG_FILTER, gl.LINEAR);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_S, gl.CLAMP_TO_EDGE);
    gl.texParameteri(gl.TEXTURE_2D, gl.TEXTURE_WRAP_T, gl.CLAMP_TO_EDGE);
    gl.pixelStorei(gl.UNPACK_PREMULTIPLY_ALPHA_WEBGL, true);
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

  /** `scene` : le canevas où la pièce est dessinée ; `x`, `y`, `radius` en pixels CSS. */
  draw(scene: HTMLCanvasElement | null, x: number, y: number, radius: number, power: number, ratio: number): void {
    const gl = this.gl;
    gl.clearColor(0, 0, 0, 0);
    gl.clear(gl.COLOR_BUFFER_BIT);
    if (!scene || power <= 0.001 || scene.width === 0 || scene.height === 0) return;
    gl.activeTexture(gl.TEXTURE0);
    gl.bindTexture(gl.TEXTURE_2D, this.texture);
    gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, scene);
    gl.uniform1i(this.uniforms.uScene, 0);
    gl.uniform2f(this.uniforms.uRes, this.canvas.width, this.canvas.height);
    gl.uniform2f(this.uniforms.uLamp, x * ratio, y * ratio);
    gl.uniform1f(this.uniforms.uRadius, radius * ratio);
    gl.uniform1f(this.uniforms.uPower, power);
    gl.drawArrays(gl.TRIANGLE_STRIP, 0, 4);
  }
}
