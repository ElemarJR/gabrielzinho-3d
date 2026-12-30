// Um só canvas para a página inteira: a rolagem conduz a câmera na abertura,
// e o mesmo boneco passa para o laboratório quando ele aparece.
import * as THREE from "three";
import { GLTFLoader } from "./lib/GLTFLoader.js";
import { OrbitControls } from "./lib/OrbitControls.js";
import { RoomEnvironment } from "./lib/RoomEnvironment.js";
import { MeshoptDecoder } from "./lib/meshopt_decoder.module.js";

const um = (s) => document.querySelector(s),
  todos = (s) => [...document.querySelectorAll(s)];
const { clamp, lerp, smoothstep } = THREE.MathUtils;
const arte = um("#arte"),
  abre = um(".abre"),
  lab = um("#palco"),
  capa = um(".montando"),
  espera = um(".espera"),
  estado = window.palco;
const calmo = matchMedia("(prefers-reduced-motion: reduce)");
const deitado = matchMedia(
  "(orientation: landscape) and (min-width: 741px), (orientation: landscape) and (max-height: 500px)",
);

// azimute, altura do alvo, distância, inclinação e deslocamento para a direita (fração da largura)
const PLANOS = {
  deitado: [
    [13, 0.9, 15.5, 3.7, 0.21],
    [22, 1.41, 5.9, 3, 0.2],
    [-10, 0.9, 15.5, 3.7, 0.21],
    [44, 1.12, 19.5, 7, 0.21],
  ],
  empe: [
    [0, 0.93, 14.2, 3.7, 0],
    [16, 1.45, 5.4, 3, 0],
    [-14, 0.93, 14.2, 3.7, 0],
    [36, 1.12, 18.5, 7, 0],
  ],
};
// Lente longa: quase sem perspectiva, como a ficha foi desenhada. As distâncias acima valem para 9 graus.
const LENTE = 2.4, ABERTURA = (2 * Math.atan(Math.tan((4.5 * Math.PI) / 180) / LENTE) * 180) / Math.PI;
const VISTAS = {
  frente: [0, 0.83, 14.2, 3.7],
  lado: [38, 0.83, 14.2, 3.7],
  golpe: [66, 0.83, 14.2, 3.7],
  perfil: [90, 0.83, 14.2, 1],
  costas: [180, 0.83, 14.2, 3.7],
  rosto: [0, 1.42, 5.6, 3.7],
  // de perto por outros lados: só os problemas conhecidos usam
  rostoLado: [38, 1.42, 5.6, 3.7],
  rostoPerfil: [90, 1.42, 5.6, 1],
  rostoCostas: [180, 1.42, 5.6, 3.7],
};
const LUTA = new Set(["Guarda", "Avancar", "Recuar", "Correr", "Agachar", "Saltar", "SaltoLongo", "Rolar", "Defender", "Chute", "Rasteira", "Voadora", "Mergulho", "Atordoado", "Cair"]);
// Velocidade do chão em cada movimento, em m/s, medida na gravação. Com três números: só entre os dois instantes.
const CHAO = { Andar: 0.89, Avancar: 2.31, Recuar: -1.96, Correr: 4.34, SaltoLongo: [4.62, 0.1, 1.65], Rolar: [3.05, 0.17, 0.67], Voadora: [2.33, 0.12, 0.83] };
// Movimentos que se leem melhor quase de lado
const DE_LADO = /Avancar|Recuar|Correr|Salto|Chute|Rasteira|Voadora/;
// O que ele faz no capítulo "Em movimento", e por quantos segundos
const DESFILE = [["Andar", 3.4], ["Correr", 3.4], ["Chute", 2.4], ["SaltoLongo", 2.7]];
const EXPRESSOES = {
  sorriso: { mouthSmileLeft: 1, mouthSmileRight: 1 },
  boca: { jawOpen: 1 },
  surpresa: { browInnerUp: 1, browOuterUpLeft: 1, browOuterUpRight: 1, eyeWideLeft: 1, eyeWideRight: 1, jawOpen: 0.6, mouthFunnel: 0.75 },
  bravo: { browDownLeft: 1, browDownRight: 1, eyeSquintLeft: 0.7, eyeSquintRight: 0.7, noseSneerLeft: 0.6, noseSneerRight: 0.6, mouthFrownLeft: 1, mouthFrownRight: 1, jawOpen: 0.5, mouthFunnel: 0.3 },
  o: { mouthFunnel: 1, jawOpen: 0.35, browInnerUp: 0.4 },
  piscar: { eyeBlinkLeft: 1, eyeBlinkRight: 1 },
};

let desenho;
try {
  desenho = new THREE.WebGLRenderer({ antialias: true, alpha: true });
} catch {
  window.modelo.catch(() => {}).then(() => window.falhou("Este navegador não abriu o 3D. Ative a aceleração gráfica e recarregue a página."));
}
if (desenho) iniciar();

function iniciar() {
  const tela = desenho.domElement;
  let modo = "pele", corteLab = 2.1, sorrisoAbertura = 0, meta = null, aceno = 0, acenoEm = 0, susto = 0, raioPronto = false, media = 16, nitidez = Math.min(devicePixelRatio, 2);
  desenho.setPixelRatio(nitidez);
  desenho.setClearColor(0, 0);
  desenho.shadowMap.enabled = true;
  desenho.shadowMap.type = THREE.PCFSoftShadowMap;

  const cena = new THREE.Scene();
  const pm = new THREE.PMREMGenerator(desenho);
  const reflexo = pm.fromScene(new RoomEnvironment(), 0.04).texture; // só para óculos, olhos, dentes e metal
  // A pintura já desconta esta luz: de frente, de lado e de costas a cor é a da ficha.
  // Por isso a luz acompanha a câmera, como no desenho.
  const luzes = new THREE.Group();
  const luz = new THREE.DirectionalLight(0xffffff, 0.33 * Math.PI);
  luz.position.set(-1.65, 4.21, 4.4);
  luz.castShadow = true;
  luz.shadow.mapSize.set(2048, 2048);
  luz.shadow.radius = 10;
  luz.shadow.intensity = 0.45;
  luz.shadow.normalBias = 0.035;
  luz.shadow.bias = -0.0004;
  Object.assign(luz.shadow.camera, { left: -1.3, right: 1.3, top: 2, bottom: -0.4, near: 1, far: 9 });
  luz.target.position.set(0, 0.8, 0);
  luzes.add(luz, luz.target);
  cena.add(luzes, new THREE.AmbientLight(0xffffff, 0.74 * Math.PI));

  // Raio X: a pele existe abaixo do corte, o fantasma acima dele.
  // O recorte é feito nos próprios efeitos: os planos de corte do three.js obrigam a compilar tudo duas vezes.
  const comum = { uCorte: { value: 3 }, uFaixa: { value: 0 }, uContorno: { value: 1 } };

  const fantasma = new THREE.ShaderMaterial({
    uniforms: comum,
    transparent: true,
    depthWrite: false,
    // brilho somado sobre um véu escuro, já com alfa multiplicado
    blending: THREE.CustomBlending,
    blendSrc: THREE.OneFactor,
    blendDst: THREE.OneMinusSrcAlphaFactor,
    vertexShader: `
      #include <common>
      #include <morphtarget_pars_vertex>
      #include <skinning_pars_vertex>
      varying vec3 vN; varying vec3 vV; varying float vY;
      void main(){
        #include <beginnormal_vertex>
        #include <morphnormal_vertex>
        #include <skinbase_vertex>
        #include <skinnormal_vertex>
        #include <defaultnormal_vertex>
        #include <begin_vertex>
        #include <morphtarget_vertex>
        #include <skinning_vertex>
        #include <project_vertex>
        vN = normalize(transformedNormal); vV = -mvPosition.xyz; vY = (modelMatrix * vec4(transformed,1.)).y;
      }`,
    fragmentShader: `
      uniform float uCorte, uFaixa; varying vec3 vN; varying vec3 vV; varying float vY;
      void main(){
        if (vY < uCorte) discard;
        float f = 1. - abs(dot(normalize(vN), normalize(vV)));
        float a = .3;
        vec3 c = vec3(.004,.03,.15)*a + mix(vec3(.1,.35,1.), vec3(.62,.9,1.), f) * (.05 + .95*pow(f,2.2));
        c += vec3(.5,.9,1.) * uFaixa * exp(-abs(vY-uCorte)*55.);
        gl_FragColor = vec4(c, a);
      }`,
  });

  const desloca = { value: 0 };
  const chao = new THREE.Mesh(
    new THREE.PlaneGeometry(9, 9).rotateX(-Math.PI / 2),
    new THREE.ShaderMaterial({
      transparent: true,
      depthWrite: false,
      uniforms: { uZ: desloca },
      vertexShader: "varying vec2 v; void main(){ v = position.xz; gl_Position = projectionMatrix*modelViewMatrix*vec4(position,1.); }",
      fragmentShader: `
        varying vec2 v; uniform float uZ;
        void main(){
          vec2 g = (v + vec2(0., uZ)) / .42, w = fwidth(g);
          vec2 l = 1. - smoothstep(vec2(0.), w*1.4, abs(fract(g-.5)-.5));
          float d = length(v), some = smoothstep(3.6, .2, d);
          float linha = max(l.x, l.y) * some * .34 * clamp(1.4 - max(w.x,w.y)*2.2, 0., 1.);
          float poca = exp(-d*d*2.2) * .42;
          float a = max(linha, poca);
          gl_FragColor = vec4(mix(vec3(.38,.6,1.), vec3(.62,.8,1.), linha/(a+.001)), a);
          #include <colorspace_fragment>
        }`,
    }),
  );
  chao.position.y = -0.002;
  const redonda = sombraRedonda();
  cena.add(chao, sombra(), redonda);

  const camera = new THREE.PerspectiveCamera(ABERTURA, 1, 4, 140),
    cameraLab = new THREE.PerspectiveCamera(ABERTURA, 1, 4, 140),
    orbita = new OrbitControls(cameraLab, tela);
  Object.assign(orbita, { enableDamping: true, enablePan: false, enableZoom: false, minDistance: 3 * LENTE, maxDistance: 22 * LENTE, maxPolarAngle: 1.6, enabled: false });
  tela.style.touchAction = "pan-y";

  let mixer, atual, lugar, corpo, quadril, cabeca, pescoco, olhos = [], ossos;
  const acoes = {}, materiais = [], fantasmas = [], morfos = [], peso = {}, alvo = {};
  const mouse = { x: 0, y: 0, vivo: false }, olhar = { x: 0, y: 0 };
  const cam = { v: null };

  function sombra() {
    const c = document.createElement("canvas");
    c.width = c.height = 512;
    const g = c.getContext("2d");
    const px = 512 / 1.15, pz = 512 / 0.95;
    const sola = [[63,672],[72,663],[92,660],[113,666],[121,680],[120,700],[113,725],[103,750],[92,780],[80,805],[62,816],[44,814],[33,800],[32,780],[38,755],[45,730],[54,700]];
    for (const [borrao, a] of [[26, 0.6], [6, 0.9]]) {
      g.filter = `blur(${borrao}px)`;
      g.fillStyle = `rgba(2,8,40,${a})`;
      for (const s of [-1, 1]) {
        g.beginPath();
        sola.forEach(([x, y], i) => g[i ? "lineTo" : "moveTo"](256 + s * x * 0.002 * px, 256 + ((765 - y) * 0.002 - 0.03) * pz));
        g.closePath();
        g.fill();
      }
    }
    const m = new THREE.Mesh(
      new THREE.PlaneGeometry(1.15, 0.95),
      new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false }),
    );
    m.rotation.x = -Math.PI / 2;
    m.position.set(0, 0.0065, 0.03);
    m.name = "sombra";
    return m;
  }

  // Na luta os pés saem do lugar: uma sombra só, embaixo do quadril, menor quanto mais alto ele estiver
  function sombraRedonda() {
    const c = document.createElement("canvas");
    c.width = c.height = 128;
    const g = c.getContext("2d"), d = g.createRadialGradient(64, 64, 0, 64, 64, 64);
    [[0, 0.75], [0.45, 0.5], [1, 0]].forEach(([p, a]) => d.addColorStop(p, `rgba(2,8,40,${a})`));
    g.fillStyle = d;
    g.fillRect(0, 0, 128, 128);
    const m = new THREE.Mesh(new THREE.PlaneGeometry(1.1, 1.1), new THREE.MeshBasicMaterial({ map: new THREE.CanvasTexture(c), transparent: true, depthWrite: false, opacity: 0 }));
    m.rotation.x = -Math.PI / 2;
    m.position.y = 0.005;
    return m;
  }

  // A versão leve guarda as posições compactadas. Esta matriz devolve a medida original, em metros.
  function preparar(m, repouso) {
    const lente = m.name === "oculos_lente";
    if (/oculos|metal|olho|dente|lingua|couro/.test(m.name)) Object.assign(m, { envMap: reflexo, envMapIntensity: m.name === "metal" ? 0.8 : m.name === "oculos_preto" ? 0.38 : /olho|couro/.test(m.name) ? 0.1 : 0.3 });
    if (lente) Object.assign(m, { depthWrite: false, opacity: 0.07, roughness: 0.02, forceSinglePass: true });
    if (m.map) m.map.anisotropy = 8;
    if (m.normalMap) m.normalMap.anisotropy = 8;
    materiais.push(m);
    const forca = lente ? 0 : /pele/.test(m.name) ? 0.24 : /cabelo/.test(m.name) ? 0.2 : /oculos|metal/.test(m.name) ? 0.1 : /olho|dente|lingua|palpebra|botao/.test(m.name) ? 0 : /tenis/.test(m.name) ? 0.12 : 0.42;
    m.onBeforeCompile = (s) => {
      Object.assign(s.uniforms, comum, { uRepouso: { value: repouso }, uForca: { value: forca } });
      s.vertexShader = "varying vec3 vP; varying float vMundoY; uniform mat4 uRepouso;\n" + s.vertexShader
        .replace("#include <begin_vertex>", "#include <begin_vertex>\nvP = (uRepouso * vec4(position,1.)).xyz;")
        .replace("#include <project_vertex>", "#include <project_vertex>\nvMundoY = (modelMatrix*vec4(transformed,1.)).y;");
      s.fragmentShader = "varying vec3 vP; varying float vMundoY; uniform float uCorte, uFaixa, uContorno, uForca;\n" + s.fragmentShader.replace("void main() {", "void main() {\nif (vMundoY > uCorte) discard;").replace(
        "#include <opaque_fragment>",
        `{ float f = 1. - clamp(dot(normal, normalize(vViewPosition)), 0., 1.);
          outgoingLight += vec3(.16,.42,1.) * uContorno * uForca * smoothstep(.015,.12,diffuseColor.g+diffuseColor.b) * pow(f, 3.2) * smoothstep(-.35,.9, abs(normal.x) + normal.y*.6);
          outgoingLight += vec3(.4,.8,1.) * uFaixa * step(.001, uForca) * exp(-abs(vMundoY-uCorte)*70.); }
        #include <opaque_fragment>`,
      );
    };
    m.customProgramCacheKey = () => "gabriel";
  }

  // Esqueleto em octaedros, com uma esfera em cada junta.
  function montarOssos(raiz) {
    const lista = [], topo = new THREE.Object3D(); // topo da cabeça, só para desenhar o osso
    raiz.traverse((o) => {
      if (!o.isBone) return;
      lista.push([o, null]);
      o.children.filter((c) => c.isBone && !/Eye$/.test(c.name)).forEach((f) => lista.push([o, f]));
      if (/Head$/.test(o.name)) lista.push([o, topo]);
    });
    const geo = new THREE.OctahedronGeometry(1, 0);
    const p = geo.attributes.position;
    for (let i = 0; i < p.count; i++) {
      const y = p.getY(i);
      p.setXYZ(i, p.getX(i), y > 0.5 ? 1 : y < -0.5 ? 0 : 0.16, p.getZ(i));
    }
    const mat = (cor, opacity) => {
      const m = new THREE.MeshBasicMaterial({ color: cor, transparent: true, opacity, depthTest: false, depthWrite: false });
      m.onBeforeCompile = (s) => {
        s.uniforms.uCorte = comum.uCorte;
        s.vertexShader = "varying float vMundoY;\n" + s.vertexShader.replace("#include <project_vertex>", "#include <project_vertex>\nvMundoY = (modelMatrix*instanceMatrix*vec4(transformed,1.)).y;");
        s.fragmentShader = "varying float vMundoY; uniform float uCorte;\n" + s.fragmentShader.replace("void main() {", "void main() {\nif (vMundoY < uCorte) discard;");
      };
      return m;
    };
    const nOssos = lista.filter((l) => l[1]).length, nJuntas = lista.length - nOssos;
    const hastes = new THREE.InstancedMesh(geo, mat(0x9fe9ff, 0.5), nOssos),
      fios = new THREE.InstancedMesh(geo, Object.assign(mat(0xffffff, 0.75), { wireframe: true }), nOssos),
      juntas = new THREE.InstancedMesh(new THREE.SphereGeometry(1, 14, 10), mat(0xffffff, 1), nJuntas);
    const grupo = new THREE.Group();
    [hastes, fios, juntas].forEach((m, i) => { m.frustumCulled = false; m.renderOrder = 20 + i; grupo.add(m); });
    const a = new THREE.Vector3(), b = new THREE.Vector3(), q = new THREE.Quaternion(), cima = new THREE.Vector3(0, 1, 0), M = new THREE.Matrix4(), e = new THREE.Vector3();
    grupo.atualizar = () => {
      let i = 0, j = 0;
      for (const [o, f] of lista) {
        a.setFromMatrixPosition(o.matrixWorld);
        if (!f) {
          const mao = /Hand.+\d|Eye/.test(o.name) ? 0.0065 : 0.014;
          juntas.setMatrixAt(j++, M.compose(a, q.identity(), e.setScalar(mao)));
          continue;
        }
        if (f === topo) b.set(0, 0.42, 0).transformDirection(o.matrixWorld).multiplyScalar(0.42);
        else b.setFromMatrixPosition(f.matrixWorld).sub(a);
        const l = b.length(), r = Math.min(0.034, l * 0.13);
        q.setFromUnitVectors(cima, b.divideScalar(l || 1));
        M.compose(a, q, e.set(r, l, r));
        hastes.setMatrixAt(i, M);
        fios.setMatrixAt(i++, M);
      }
      [hastes, fios, juntas].forEach((m) => (m.instanceMatrix.needsUpdate = true));
    };
    return grupo;
  }

  // O raio X é preparado em segundo plano, com o boneco já em cena.
  async function prepararRaioX(malhas, raiz) {
    for (const o of malhas) {
      if (o.material.name === "oculos_lente") continue;
      const f = o.isSkinnedMesh ? new THREE.SkinnedMesh(o.geometry, fantasma) : new THREE.Mesh(o.geometry, fantasma);
      if (o.isSkinnedMesh) f.bind(o.skeleton, o.bindMatrix);
      if (o.morphTargetInfluences) {
        f.morphTargetInfluences = o.morphTargetInfluences;
        f.morphTargetDictionary = o.morphTargetDictionary;
      }
      f.frustumCulled = false;
      f.renderOrder = 10;
      f.visible = false;
      o.add(f);
      fantasmas.push(f);
    }
    ossos = montarOssos(raiz);
    ossos.visible = false;
    cena.add(ossos);
    ossos.atualizar();
    await desenho.compileAsync(cena, camera).catch(() => {});
    raioPronto = true;
    if (lugar === arte) {
      // já deixa o laboratório com uma imagem, para quem rolar até lá
      mudar(lab);
      mudar(arte);
    }
  }

  function tocar(nome, vezes) {
    const a = acoes[nome];
    if (!a || a === atual) return;
    a.reset().setLoop(vezes ? THREE.LoopOnce : THREE.LoopRepeat, vezes || Infinity);
    a.clampWhenFinished = true;
    a.play();
    if (atual) atual.crossFadeTo(a, 0.4, false);
    atual = a;
  }

  function vista(nome, ja) {
    const [az, y, d, el] = VISTAS[nome];
    const estreito = Math.max(1, (/^rosto/.test(nome) ? 0.86 : nome === "golpe" ? 0.8 : 0.55) / cameraLab.aspect);
    const p = ponto(az, y, d * estreito, el);
    meta = { alvo: new THREE.Vector3(0, y, 0), p };
    if (ja) {
      orbita.target.copy(meta.alvo);
      cameraLab.position.copy(p);
      meta = null;
    }
    const botao = nome.replace(/^rosto(?=.)/, "").toLowerCase();
    todos("[data-v]").forEach((b) => b.setAttribute("aria-pressed", b.dataset.v === botao));
  }
  addEventListener("ver", (e) => {
    cam.lab = true;
    if (e.detail) vista(e.detail, true);
  });
  function ponto(az, y, d, el) {
    d *= LENTE;
    az *= Math.PI / 180;
    el *= Math.PI / 180;
    return new THREE.Vector3(Math.sin(az) * Math.cos(el) * d, y + Math.sin(el) * d, Math.cos(az) * Math.cos(el) * d);
  }

  function medir() {
    if (!lugar) return;
    const w = lugar.clientWidth, h = lugar.clientHeight;
    if (!w || !h) return;
    const c = lugar === lab ? cameraLab : camera;
    c.aspect = w / h;
    if (lugar === lab) c.setViewOffset(w, h, 0, 22, w, h); // sobe um pouco, por causa dos botões
    c.updateProjectionMatrix();
    desenho.setSize(w, h, true);
    if (!window.parado) quadro(0);
  }
  function mudar(novo) {
    if (lugar === novo) return;
    if (corpo && lugar) deixarRetrato();
    lugar = novo;
    const noLab = novo === lab;
    orbita.enabled = noLab;
    novo.prepend(tela);
    tela.style.pointerEvents = noLab ? "auto" : "none";
    tela.style.touchAction = "pan-y";
    if (corpo) tocar(noLab ? um(".movimentos [aria-pressed=true]").dataset.a : animacaoDoCapitulo());
    medir();
    if (noLab && !cam.lab) {
      cam.lab = true;
      vista("frente", true);
    }
    if (corpo) quadro(0);
    novo.querySelector(".retrato")?.remove();
  }
  // Há um só boneco vivo. Onde ele não está, fica a última imagem dele.
  function deixarRetrato() {
    quadro(0);
    const c = document.createElement("canvas");
    c.className = "retrato";
    c.width = tela.width;
    c.height = tela.height;
    c.getContext("2d").drawImage(tela, 0, 0);
    lugar.querySelector(".retrato")?.remove();
    tela.after(c);
  }
  let desfile = 0;
  function animacaoDoCapitulo() {
    if (estado.capitulo !== 3) return "Parado";
    if (calmo.matches) return "Andar";
    let t = desfile % DESFILE.reduce((s, d) => s + d[1], 0);
    return DESFILE.find((d) => (t -= d[1]) < 0)[0];
  }

  const visivel = new Map([[arte, 0], [lab, 0]]);
  const vigia = new IntersectionObserver((es) => {
    es.forEach((e) => visivel.set(e.target, e.isIntersecting ? e.intersectionRect.height : 0));
    if (visivel.get(lab) > visivel.get(arte)) mudar(lab);
    else if (visivel.get(arte)) mudar(arte);
  }, { threshold: [0, 0.05, 0.1, 0.2, 0.35, 0.5, 0.75, 1] });

  const vetor = new THREE.Vector3(), qm = new THREE.Quaternion(), qp = new THREE.Quaternion(), eu = new THREE.Euler();
  function girar(osso, yaw, pitch) {
    osso.parent.getWorldQuaternion(qp);
    qm.setFromEuler(eu.set(pitch, yaw, 0, "YXZ"));
    osso.quaternion.premultiply(qp.clone().invert().multiply(qm).multiply(qp));
    osso.updateMatrixWorld(true);
  }

  function quadro(dt) {
    if (!lugar) return;
    susto -= dt;
    const noLab = lugar === lab, passo = noLab ? 0 : estado.passo;
    const k = (v) => (dt ? 1 - Math.exp(-dt * v) : 1);
    let corte = corteLab;

    if (!noLab) {
      const P = deitado.matches ? PLANOS.deitado : PLANOS.empe, i = Math.min(2, Math.floor(passo)), t = smoothstep(passo - i, 0.18, 0.82);
      const v = P[i].map((a, n) => lerp(a, P[i + 1][n], t));
      if (!cam.v || calmo.matches) cam.v = v;
      else cam.v = cam.v.map((a, n) => lerp(a, v[n], k(9)));
      const [az, y, d, el, dx] = cam.v, w = lugar.clientWidth, h = lugar.clientHeight;
      const cabe = Math.max(1, (y > 1.2 ? 0.8 : 0.5) / (w / h));
      camera.position.copy(ponto(az, y, d * cabe, el));
      camera.lookAt(0, y, 0);
      camera.setViewOffset(w, h, -dx * w, 0, w, h);
      corte = passo < 2.3 ? lerp(2.05, -0.06, smoothstep(passo, 1.6, 2.02)) : lerp(-0.06, 2.05, smoothstep(passo, 2.36, 2.8));
      if (aceno && estado.capitulo !== acenoEm) aceno = 0;
      desfile = estado.capitulo === 3 ? desfile + dt : 0;
      if (corpo && !aceno) tocar(animacaoDoCapitulo());
      sorrisoAbertura = lerp(sorrisoAbertura, Math.abs(passo - 1) < 0.45 ? 0.85 : 0, k(5));
    } else {
      sorrisoAbertura = 0;
      const destino = modo === "raiox" ? -0.06 : 2.05;
      corteLab = calmo.matches ? destino : corteLab + clamp(destino - corteLab, -dt * 2.2, dt * 2.2);
      corte = corteLab;
      if (meta) {
        orbita.target.lerp(meta.alvo, k(7));
        cameraLab.position.lerp(meta.p, k(7));
        if (cameraLab.position.distanceTo(meta.p) < 0.01) meta = null;
      }
      orbita.update();
    }

    if (corpo) {
      // devolve a pose do relógio antes de somar expressão e olhar
      for (const m of morfos) if (m.base) m.base.forEach((v, i) => (m.morphTargetInfluences[i] = v));
      for (const o of olhos.concat(cabeca, pescoco)) if (o.base) o.quaternion.copy(o.base);
      mixer.update(dt);
      const quer = {};
      for (const e in EXPRESSOES) {
        peso[e] = lerp(peso[e] || 0, (noLab ? alvo[e] : susto > 0 && e === "surpresa") ? 1 : 0, k(10));
        const v = e === "sorriso" ? Math.max(peso[e], sorrisoAbertura) : peso[e];
        for (const n in EXPRESSOES[e]) quer[n] = Math.max(quer[n] || 0, v * EXPRESSOES[e][n]);
      }
      quer.jawOpen = Math.max(quer.jawOpen, sorrisoAbertura * 0.42);
      for (const m of morfos) {
        m.base = m.morphTargetInfluences.slice();
        for (const n in quer) {
          const i = m.morphTargetDictionary[n];
          if (i !== undefined) m.morphTargetInfluences[i] = Math.min(1, m.base[i] + quer[n]);
        }
      }
      corpo.updateMatrixWorld(true);
      for (const o of olhos.concat(cabeca, pescoco)) (o.base ||= new THREE.Quaternion()).copy(o.quaternion);
      const segue = !noLab && mouse.vivo && !calmo.matches && passo < 2.6;
      let mx = 0, my = 0;
      if (segue) {
        const r = lugar.getBoundingClientRect();
        vetor.setFromMatrixPosition(cabeca.matrixWorld).project(camera);
        mx = clamp((mouse.x - (r.left + ((vetor.x + 1) / 2) * r.width)) / (innerWidth * 0.42), -1.3, 1.3);
        my = clamp((mouse.y - (r.top + ((1 - vetor.y) / 2) * r.height)) / (innerHeight * 0.55), -1, 1);
      }
      olhar.x = lerp(olhar.x, mx, k(6));
      olhar.y = lerp(olhar.y, my, k(6));
      const az = noLab ? 0 : (cam.v[0] * Math.PI) / 180 * (segue ? 0.55 : 0);
      if (!noLab) {
        girar(pescoco, olhar.x * 0.14 + az * 0.25, olhar.y * 0.06);
        girar(cabeca, olhar.x * 0.24 + az * 0.5, olhar.y * 0.13);
        olhos.forEach((o) => girar(o, olhar.x * 0.17, olhar.y * 0.09));
      }
      if (!raioPronto) corte = 2.05;
      const aberto = corte < 2;
      fantasmas.forEach((f) => (f.visible = aberto));
      if (ossos) ossos.visible = aberto;
      if (aberto) ossos.atualizar();
      const andando = acoes.Andar?.isRunning() ? acoes.Andar.getEffectiveWeight() : 0;
      for (const n in CHAO) {
        const a = acoes[n], c = CHAO[n];
        if (a?.isRunning() && (c.length === undefined || (a.time > c[1] && a.time < c[2]))) desloca.value += dt * (c[0] ?? c) * a.getEffectiveWeight();
      }
      let lutando = 0;
      for (const n of LUTA) if (acoes[n]?.isRunning()) lutando = Math.max(lutando, acoes[n].getEffectiveWeight());
      vetor.setFromMatrixPosition(quadril.matrixWorld);
      redonda.position.set(vetor.x, 0.005, vetor.z);
      redonda.scale.setScalar(clamp(1.25 - Math.max(0, vetor.y - 0.6) * 0.7, 0.5, 1.25));
      redonda.material.opacity = lutando * clamp(1.1 - Math.max(0, vetor.y - 0.6), 0.3, 1);
      corpo.parent.getObjectByName("sombra").material.opacity = (1 - 0.55 * andando) * (1 - lutando);
    }
    if (corte > 2.04) corte = 9; // sem raio X, nada é cortado, nem no alto do salto
    comum.uCorte.value = corte;
    comum.uFaixa.value = smoothstep(corte, -0.05, 0.1) * (1 - smoothstep(corte, 1.92, 2.04));
    const olho = noLab ? cameraLab : camera;
    luzes.rotation.y = Math.atan2(olho.position.x, olho.position.z);
    desenho.render(cena, olho);
  }

  const relogio = new THREE.Clock();
  function volta() {
    requestAnimationFrame(volta);
    const real = relogio.getDelta(), dt = Math.min(real, 0.05);
    if (window.parado || document.hidden || !lugar || !visivel.get(lugar)) return;
    quadro(dt);
    // Em máquina lenta, abre mão de nitidez para manter o movimento.
    media += (clamp(real * 1000, 0, 200) - media) * 0.04;
    if (corpo && media > 48 && nitidez > 1) {
      nitidez = Math.max(1, nitidez - 0.5);
      media = 16;
      desenho.setPixelRatio(nitidez);
      medir();
    }
  }

  // Interação
  addEventListener("pointermove", (e) => {
    if (e.pointerType !== "mouse") return;
    Object.assign(mouse, { x: e.clientX, y: e.clientY, vivo: true });
    abre.classList.toggle("sobre", lugar === arte && sobreEle(e));
  });
  document.addEventListener("pointerleave", () => (mouse.vivo = false));
  const sobreEle = (e) => {
    if (!corpo || e.target.closest?.("a,button") || !e.target.closest?.(".abre")) return false;
    const r = arte.getBoundingClientRect(), dx = cam.v?.[4] || 0;
    return e.clientY < r.bottom - r.height * 0.1 && Math.abs(e.clientX - (r.left + r.width * (0.5 + dx))) < r.height * 0.24;
  };
  abre.addEventListener("click", (e) => {
    if (lugar !== arte || !sobreEle(e)) return;
    if (estado.capitulo === 1) susto = 1.1;
    else if (estado.capitulo < 3) acenar();
  });
  function acenar() {
    if (aceno || !acoes.Acenar) return;
    aceno = 1;
    acenoEm = estado.capitulo;
    tocar("Acenar", 1);
  }

  orbita.addEventListener("start", () => {
    meta = null;
    cam.automatica = false;
    todos("[data-v]").forEach((b) => b.setAttribute("aria-pressed", false));
  });
  const marcar = (grupo, b) => todos(`${grupo} button`).forEach((x) => x.setAttribute("aria-pressed", x === b));
  um("#mexa").addEventListener("click", (e) => {
    const b = e.target.closest("button");
    if (!b || !corpo) return;
    const d = b.dataset;
    if (d.v) {
      cam.automatica = false;
      vista(d.v, calmo.matches);
    }
    if (d.z) {
      const v = cameraLab.position.clone().sub(orbita.target);
      v.setLength(clamp(v.length() * (d.z < 0 ? 0.76 : 1.32), 3.4 * LENTE, 22 * LENTE));
      meta = { alvo: orbita.target.clone(), p: v.add(orbita.target) };
    }
    if (d.a) {
      marcar(".movimentos", b);
      tocar(d.a);
      if (LUTA.has(d.a)) {
            // o ângulo acompanha o golpe, até a pessoa girar por conta própria
        const angulo = DE_LADO.test(d.a) ? "golpe" : "lado";
        if (!cam.lutaVista || cam.automatica) vista(angulo, calmo.matches);
        cam.automatica ??= true;
        cam.lutaVista = true;
        const alto = /Saltar|Voadora/.test(d.a);
        if (alto || /Cair|Vencer/.test(d.a)) {
          // abre o quadro, no mesmo ângulo, para caber o salto
          const v = meta ? meta.p.clone().sub(meta.alvo) : cameraLab.position.clone().sub(orbita.target), a = new THREE.Vector3(0, alto ? 1.3 : 1.06, 0);
          v.setLength(clamp((alto ? 22 : 18.5) * LENTE * Math.max(1, 0.55 / cameraLab.aspect), v.length(), 22 * LENTE));
          meta = { alvo: a, p: v.add(a) };
        }
      }
    }
    if (d.e) {
      alvo[d.e] = !alvo[d.e];
      b.setAttribute("aria-pressed", alvo[d.e]);
      if (alvo[d.e] && !cam.rostoVisto) {
        cam.rostoVisto = true;
        vista("rosto", calmo.matches);
      }
    }
    if (d.m) {
      marcar("#modos", b);
      modo = d.m;
      materiais.forEach((m) => (m.wireframe = modo === "malha"));
    }
    if (b.id === "foto") {
      // só o boneco: sem malha do chão e sem o contorno azul do palco
      chao.visible = false;
      comum.uContorno.value = 0;
      quadro(0);
      chao.visible = true;
      comum.uContorno.value = 1;
      tela.toBlob((arquivo) => {
        const a = document.createElement("a");
        a.href = URL.createObjectURL(arquivo);
        a.download = "gabrielzinho.png";
        a.click();
        setTimeout(() => URL.revokeObjectURL(a.href), 5000);
      });
    }
  });

  // Carga: pagina.js baixa o arquivo e cuida do aguarde
  vigia.observe(arte);
  vigia.observe(lab);
  const medidor = new ResizeObserver(medir);
  medidor.observe(arte);
  medidor.observe(lab);
  volta();
  window.modelo
    .then((b) => new GLTFLoader().setMeshoptDecoder(MeshoptDecoder).parseAsync(b, ""))
    .then(async (g) => {
      const malhas = [], vistos = new Set();
      g.scene.traverse((o) => {
        if (o.isMesh) malhas.push(o);
        if (/Head$/.test(o.name)) cabeca = o;
        if (/Neck$/.test(o.name)) pescoco = o;
        if (/Hips$/.test(o.name)) quadril = o;
        if (/(Left|Right)Eye$/.test(o.name)) olhos.push(o);
      });
      g.scene.updateMatrixWorld(true);
      for (const o of malhas) {
        const m = o.material, vidro = m.name === "oculos_lente";
        o.frustumCulled = false;
        o.castShadow = !/oculos|metal/.test(m.name);
        o.receiveShadow = !vidro;
        if (!vistos.has(m)) {
          const osso = o.skeleton?.bones.indexOf(cabeca) ?? -1;
          preparar(m, osso < 0 ? new THREE.Matrix4() : new THREE.Matrix4().multiplyMatrices(cabeca.matrixWorld, o.skeleton.boneInverses[osso]).multiply(o.bindMatrix));
          vistos.add(m);
        }
        if (o.morphTargetDictionary) morfos.push(o);
      }
      cena.add(g.scene);
      mixer = new THREE.AnimationMixer(g.scene);
      mixer.addEventListener("finished", () => {
        aceno = 0;
        if (lugar === arte) tocar(animacaoDoCapitulo());
      });
      for (const c of g.animations) acoes[c.name] = mixer.clipAction(c);
      corpo = g.scene;
      capa.classList.add("quase");
      await desenho.compileAsync(cena, camera).catch(() => {});
      tocar(lugar === lab ? "Parado" : animacaoDoCapitulo());
      quadro(0);
      await new Promise((r) => setTimeout(r, calmo.matches ? 0 : 350)); // deixa o preenchimento chegar ao topo
      espera.remove();
      tela.classList.add("pronto");
      capa.classList.add("fora");
      setTimeout(() => capa.remove(), 900);
      setTimeout(() => prepararRaioX(malhas, g.scene), 700);
      if (lugar === arte && estado.passo < 0.4 && !calmo.matches) setTimeout(acenar, 900);
      const raiox = (liga) => {
        if (!raioPronto) return;
        fantasmas.forEach((f) => (f.visible = liga));
        ossos.visible = liga;
        if (liga) ossos.atualizar();
        comum.uCorte.value = liga ? -1 : 3;
      };
      window.boneco = { luzes, LENTE, ABERTURA, raiox, corpo, get raioPronto() { return raioPronto; }, THREE, cena, camera, cameraLab, desenho, mixer, acoes, quadro, tocar, vista, orbita, cam, estado, comum, chao, acenar };
    })
    .catch((e) => {
      console.error(e);
      window.falhou("O modelo não carregou. Verifique a conexão e recarregue a página.");
    });
}
