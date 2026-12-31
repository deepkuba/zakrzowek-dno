import * as THREE from 'three';
import { OrbitControls } from './vendor/controls/OrbitControls.js';
import { GLTFLoader } from './vendor/loaders/GLTFLoader.js';

const $ = id => document.getElementById(id);
const stage = $('stage');
const status = $('status');
const controlsUI = [...document.querySelectorAll('.workspace button, .workspace input')];
controlsUI.forEach(el => { el.disabled = true; });
let renderer;

async function init() {
  renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true, powerPreference: 'high-performance' });
  renderer.setPixelRatio(Math.min(window.devicePixelRatio || 1, 2));
  renderer.outputColorSpace = THREE.SRGBColorSpace;
  renderer.toneMapping = THREE.ACESFilmicToneMapping;
  renderer.toneMappingExposure = 1.05;
  renderer.shadowMap.enabled = true;
  renderer.shadowMap.type = THREE.PCFSoftShadowMap;
  $('viewport').appendChild(renderer.domElement);
  renderer.domElement.setAttribute('aria-label', 'Model dna 3D — obracaj przeciągając');
  renderer.domElement.addEventListener('webglcontextlost', e => {
    e.preventDefault();
    status.hidden = false;
    status.textContent = 'Podgląd 3D został wstrzymany. Odśwież stronę, aby go przywrócić.';
  });

  const scene = new THREE.Scene();
  const camera = new THREE.PerspectiveCamera(36, 1, .005, 20);
  const controls = new OrbitControls(camera, renderer.domElement);
  let needsRender = true;
  controls.addEventListener('change', () => { needsRender = true; });
  controlsUI.forEach(el => {
    el.addEventListener('input', () => { needsRender = true; });
    el.addEventListener('change', () => { needsRender = true; });
    el.addEventListener('click', () => { needsRender = true; });
  });
  controls.enableDamping = true;
  controls.dampingFactor = .09;
  controls.minDistance = .16;
  controls.maxDistance = 3;
  controls.maxPolarAngle = Math.PI * .48;
  controls.screenSpacePanning = true;
  controls.zoomSpeed = .8;
  controls.rotateSpeed = .65;
  const group = new THREE.Group();
  group.scale.y = 1.4;
  scene.add(group);
  scene.add(new THREE.HemisphereLight('#e7ede2', '#1d3338', 1.4));
  const key = new THREE.DirectionalLight('#fff1d2', 2.2);
  key.position.set(-.7, 1.4, -.4);
  key.castShadow = true;
  key.shadow.mapSize.set(2048, 2048);
  Object.assign(key.shadow.camera, { left: -.7, right: .7, top: .7, bottom: -.7, near: .1, far: 4 });
  key.shadow.bias = -.00012;
  key.shadow.normalBias = .001;
  scene.add(key);
  const fill = new THREE.DirectionalLight('#b8d7dc', .8);
  fill.position.set(.9, .3, 1);
  scene.add(fill);

  const loader = new GLTFLoader();
  const [meta, terrainGLTF, waterGLTF] = await Promise.all([
    fetch('assets/model.json').then(r => { if (!r.ok) throw new Error('Dane modelu są niedostępne'); return r.json(); }),
    loader.loadAsync('models/zakrzowek-v2.glb'),
    loader.loadAsync('assets/water-footprint.glb'),
  ]);
  const landMaterial = new THREE.MeshStandardMaterial({ color: '#cecbb4', roughness: .97, metalness: 0, side: THREE.DoubleSide });
  const depthMaterial = new THREE.MeshStandardMaterial({ vertexColors: true, roughness: .97, metalness: 0, side: THREE.DoubleSide });
  const terrain = terrainGLTF.scene;
  const landMeshes = [];
  terrain.traverse(obj => {
    if (!obj.isMesh) return;
    obj.geometry.computeVertexNormals();
    obj.material = landMaterial;
    obj.castShadow = true;
    obj.receiveShadow = true;
    landMeshes.push(obj);
  });
  group.add(terrain);

  const water = waterGLTF.scene;
  const waterMaterial = new THREE.MeshBasicMaterial({
    color: '#2b989b', transparent: true, opacity: .47,
    side: THREE.DoubleSide, depthWrite: false,
  });
  water.traverse(obj => { if (obj.isMesh) { obj.material = waterMaterial; obj.renderOrder = 2; } });
  group.add(water);

  // The shoreline side closes the visual cutaway; the printable export is a
  // separately validated watertight solid, not this presentation-only skirt.
  const skirtPos = [];
  for (let i = 1; i < meta.rim.length; i++) {
    const a = meta.rim[i - 1], b = meta.rim[i];
    skirtPos.push(a[0],0,a[2], b[0],0,b[2], b[0],-.138,b[2],
                  a[0],0,a[2], b[0],-.138,b[2], a[0],-.138,a[2]);
  }
  const skirtGeometry = new THREE.BufferGeometry();
  skirtGeometry.setAttribute('position', new THREE.Float32BufferAttribute(skirtPos, 3));
  skirtGeometry.computeVertexNormals();
  const skirt = new THREE.Mesh(skirtGeometry, new THREE.MeshStandardMaterial({ color: '#344e4c', roughness: 1, side: THREE.DoubleSide }));
  group.add(skirt);

  const shoreline = new THREE.LineLoop(
    new THREE.BufferGeometry().setFromPoints(meta.shoreline.map(p => new THREE.Vector3(p[0], .00035, p[2]))),
    new THREE.LineBasicMaterial({ color: '#a9beb0', transparent: true, opacity: .5 })
  );
  group.add(shoreline);

  const road = new THREE.Group();
  const roadCurve = new THREE.CatmullRomCurve3(meta.route.map(p => new THREE.Vector3(p[0], p[1] + .00065, p[2])), false, 'centripetal');
  const roadHighlight = new THREE.Mesh(new THREE.TubeGeometry(roadCurve, meta.route.length, .00072, 5, false),
    new THREE.MeshBasicMaterial({ color: '#ffbf67' }));
  road.add(roadHighlight);
  const endMarker = new THREE.Mesh(new THREE.SphereGeometry(.0025, 12, 8), new THREE.MeshBasicMaterial({ color: '#ffcf85' }));
  endMarker.position.fromArray(meta.route[0]); endMarker.position.y += .001;
  road.add(endMarker);
  group.add(road);

  const ground = new THREE.Mesh(new THREE.PlaneGeometry(3,3), new THREE.ShadowMaterial({ opacity: .16 }));
  ground.rotation.x = -Math.PI / 2;
  ground.position.y = -.36;
  ground.receiveShadow = true;
  scene.add(ground);

  const labels = meta.anchors.map(a => {
    const el = document.createElement('span');
    el.className = 'model-label'; el.textContent = a.label;
    $('labels').appendChild(el);
    return { el, position: new THREE.Vector3(...a.position) };
  });
  const profilePath = meta.profile.filter((_,i) => i % 4 === 0 || i === meta.profile.length - 1)
    .map((p,i) => `${i ? 'L' : 'M'}${(15 + p[0]*485).toFixed(2)},${(18 + p[1]/32*88).toFixed(2)}`).join(' ');
  $('profile').innerHTML = `<defs><linearGradient id="profile-fill" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#ba813c" stop-opacity=".2"/><stop offset="1" stop-color="#ba813c" stop-opacity=".02"/></linearGradient></defs><path d="M15 18V112H500" fill="none" stroke="#d3d9cd"/><path d="${profilePath} L500 112 L15 112Z" fill="url(#profile-fill)"/><path d="${profilePath}" fill="none" stroke="#ac7332" stroke-width="2"/><text x="19" y="14" fill="#667474" font-size="9">0 m</text><text x="476" y="123" fill="#667474" font-size="9">~28 m</text>`;

  let view = 'perspective';
  function setView(name) {
    view = name;
    const mobile = stage.clientWidth < 600;
    camera.up.set(0,1,0);
    if (name === 'top') {
      controls.target.set(0,-.045,0);
      camera.position.set(0,mobile ? 1.95 : 1.7,.0001);
      $('view-caption').textContent = 'Rzut z góry. Czytelny przebieg drogi.';
    } else if (name === 'ramp') {
      const target = new THREE.Vector3(...meta.anchors[1].position);
      target.y = -.04 * group.scale.y;
      controls.target.copy(target);
      camera.position.copy(target).add(new THREE.Vector3(-.25,.44,.28).multiplyScalar(mobile ? 1.12 : 1));
      $('view-caption').textContent = 'Zakręt drogi wokół skalnej półki.';
    } else {
      controls.target.set(0,-.055,0);
      camera.position.set(.54,1.14,1.05).multiplyScalar(mobile ? 1.17 : 1);
      $('view-caption').textContent = 'Dwie niecki. Jeden dawny kamieniołom.';
    }
    document.querySelectorAll('[data-view]').forEach(el => el.setAttribute('aria-pressed', String(el.dataset.view === name)));
    controls.update();
  }

  function updateWater() {
    const level = Number($('water-level').value);
    water.position.y = level / meta.maxDepth * meta.relief;
    water.visible = $('water-visible').checked && level > -32;
    $('water-value').textContent = level <= -32 ? 'Bez wody' : `${level < 0 ? '−' : ''}${Math.abs(level)} m`;
    $('scene-note').textContent = !water.visible ? 'Odsłonięty kształt dna · tafla wody ukryta' :
      level === 0 ? 'Pełny zbiornik · orientacyjny poziom odniesienia' : `Poziom wody obniżony o ${Math.abs(level)} m`;
  }
  function updateRelief() {
    group.scale.y = Number($('relief').value);
    $('relief-value').textContent = `${group.scale.y.toFixed(1).replace('.',',')}×`;
  }
  document.querySelectorAll('[data-view]').forEach(el => el.addEventListener('click', () => setView(el.dataset.view)));
  $('water-level').addEventListener('input', updateWater);
  $('water-visible').addEventListener('change', updateWater);
  $('relief').addEventListener('input', updateRelief);
  $('road-visible').addEventListener('change', () => { road.visible = $('road-visible').checked; });
  $('labels-visible').addEventListener('change', () => { $('labels').hidden = !$('labels-visible').checked; });
  $('depth-colors').addEventListener('change', () => {
    landMeshes.forEach(mesh => { mesh.material = $('depth-colors').checked ? depthMaterial : landMaterial; });
    $('legend').hidden = !$('depth-colors').checked;
  });
  $('reset').addEventListener('click', () => {
    $('water-level').value = -16; $('relief').value = 1.4;
    $('water-visible').checked = $('road-visible').checked = $('labels-visible').checked = true;
    $('depth-colors').checked = false;
    landMeshes.forEach(mesh => { mesh.material = landMaterial; });
    $('legend').hidden = true; $('labels').hidden = false; road.visible = true;
    updateRelief(); updateWater(); setView('perspective');
  });

  function resize() {
    const width = stage.clientWidth, height = stage.clientHeight;
    camera.aspect = width / height;
    camera.updateProjectionMatrix();
    renderer.setSize(width, height);
    needsRender = true;
  }
  new ResizeObserver(resize).observe(stage);
  resize(); updateWater(); setView('perspective');
  const projected = new THREE.Vector3();
  const world = new THREE.Vector3();
  const labelRay = new THREE.Raycaster();
  let active = true;
  new IntersectionObserver(([entry]) => { active = entry.isIntersecting; needsRender = true; }, { rootMargin: '100px' }).observe(stage);
  function render() {
    if (active && !document.hidden) {
      controls.update();
      if (!needsRender) return;
      needsRender = false;
      group.updateMatrixWorld();
      renderer.render(scene, camera);
      if (!$('labels').hidden) labels.forEach(({el,position},i) => {
        world.copy(position); world.y += .003; group.localToWorld(world);
        projected.copy(world).project(camera);
        const x = (projected.x * .5 + .5) * stage.clientWidth;
        const y = (-projected.y * .5 + .5) * stage.clientHeight;
        let visible = projected.z < 1 && x > 8 && x < stage.clientWidth - 135 && y > 65 && y < stage.clientHeight - 130;
        if (view === 'ramp' && i > 1) visible = false;
        if (visible) {
          labelRay.set(camera.position, world.clone().sub(camera.position).normalize());
          const hit = labelRay.intersectObjects(landMeshes, false)[0];
          if (hit && hit.distance < camera.position.distanceTo(world) - .008) visible = false;
        }
        el.hidden = !visible;
        if (visible) el.style.transform = `translate(${x+7}px,${y-10}px)`;
      });
    }
  }
  renderer.setAnimationLoop(render);
  controlsUI.forEach(el => { el.disabled = false; });
  $('fallback').hidden = true;
  status.hidden = true;
  document.documentElement.dataset.modelReady = 'true';
}

init().catch(error => {
  console.error(error);
  status.textContent = 'Nie udało się uruchomić podglądu 3D. Poniżej możesz pobrać model; widoczny obraz jest podglądem statycznym.';
  status.hidden = false;
  $('fallback').hidden = false;
  document.documentElement.dataset.modelReady = 'error';
});
