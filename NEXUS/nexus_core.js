// nexus_core.js - 3D Quantum Matrix Visualization
const container = document.getElementById('canvas-container');

// Scene, Camera, Renderer
const scene = new THREE.Scene();
scene.fog = new THREE.FogExp2(0x0a0a0f, 0.002);

const camera = new THREE.PerspectiveCamera(75, window.innerWidth / window.innerHeight, 0.1, 1000);
camera.position.z = 40;
camera.position.y = 10;
camera.lookAt(0, 0, 0);

const renderer = new THREE.WebGLRenderer({ antialias: true, alpha: true });
renderer.setSize(window.innerWidth, window.innerHeight);
renderer.setPixelRatio(Math.min(window.devicePixelRatio, 2));
container.appendChild(renderer.domElement);

// Create Core Sphere (Hologram)
const coreGeometry = new THREE.IcosahedronGeometry(8, 2);
const coreMaterial = new THREE.MeshBasicMaterial({
    color: 0x00f0ff,
    wireframe: true,
    transparent: true,
    opacity: 0.15
});
const core = new THREE.Mesh(coreGeometry, coreMaterial);
scene.add(core);

const outerCoreGeometry = new THREE.IcosahedronGeometry(12, 1);
const outerCoreMaterial = new THREE.MeshBasicMaterial({
    color: 0x8a2be2,
    wireframe: true,
    transparent: true,
    opacity: 0.1
});
const outerCore = new THREE.Mesh(outerCoreGeometry, outerCoreMaterial);
scene.add(outerCore);

// Particles representing Data/Q-Bits
const particlesGeometry = new THREE.BufferGeometry();
const particlesCount = 2000;
const posArray = new Float32Array(particlesCount * 3);
const colorsArray = new Float32Array(particlesCount * 3);

for (let i = 0; i < particlesCount * 3; i += 3) {
    // Spherical distribution
    const radius = 15 + Math.random() * 25;
    const theta = Math.random() * 2 * Math.PI;
    const phi = Math.acos((Math.random() * 2) - 1);

    posArray[i] = radius * Math.sin(phi) * Math.cos(theta);
    posArray[i + 1] = radius * Math.sin(phi) * Math.sin(theta);
    posArray[i + 2] = radius * Math.cos(phi);

    // Mix neon blue and purple colors
    const mix = Math.random();
    colorsArray[i] = mix > 0.5 ? 0 : 0.54; // R
    colorsArray[i + 1] = mix > 0.5 ? 0.94 : 0.17; // G
    colorsArray[i + 2] = mix > 0.5 ? 1 : 0.89; // B
}

particlesGeometry.setAttribute('position', new THREE.BufferAttribute(posArray, 3));
particlesGeometry.setAttribute('color', new THREE.BufferAttribute(colorsArray, 3));

const particleMaterial = new THREE.PointsMaterial({
    size: 0.15,
    vertexColors: true,
    blending: THREE.AdditiveBlending,
    transparent: true
});

const particleMesh = new THREE.Points(particlesGeometry, particleMaterial);
scene.add(particleMesh);

// Post-processing / Base Animation Loop
let frame = 0;
let qbits = 0;
const qbitEl = document.getElementById('qbit-counter');

function animate() {
    requestAnimationFrame(animate);

    // Rotations
    core.rotation.y += 0.005;
    core.rotation.z += 0.002;

    outerCore.rotation.y -= 0.003;
    outerCore.rotation.x += 0.004;

    particleMesh.rotation.y += 0.001;

    // Throbbing effect
    const scale = 1 + Math.sin(frame * 0.05) * 0.05;
    core.scale.set(scale, scale, scale);

    // Q-bit simulation update
    if (frame % 10 === 0) {
        qbits = Math.floor(qbits + Math.random() * 15);
        if (qbits > 4096) qbits = Math.floor(Math.random() * 100);
        if (qbitEl) qbitEl.innerText = qbits;
    }

    renderer.render(scene, camera);
    frame++;
}

animate();

// Resizing
window.addEventListener('resize', () => {
    camera.aspect = window.innerWidth / window.innerHeight;
    camera.updateProjectionMatrix();
    renderer.setSize(window.innerWidth, window.innerHeight);
});

// Expose interactions to window
window.triggerOverload = () => {
    gsap.to(coreMaterial.color, { r: 1, g: 0.2, b: 0.4, duration: 0.5 });
    gsap.to(outerCoreMaterial.color, { r: 1, g: 0, b: 0, duration: 0.5 });
    gsap.to(core.scale, { x: 1.5, y: 1.5, z: 1.5, duration: 0.5, yoyo: true, repeat: 3 });

    setTimeout(() => {
        gsap.to(coreMaterial.color, { r: 0, g: 0.94, b: 1, duration: 1 });
        gsap.to(outerCoreMaterial.color, { r: 0.54, g: 0.17, b: 0.89, duration: 1 });
    }, 2000);

    // Send message to terminal
    if (window.nexusPrint) {
        window.nexusPrint("WARNING: OVERLOAD INITIATED. Q-CORE TEMPERATURE CRITICAL.", "system");
        setTimeout(() => window.nexusPrint("Cooling sequence activated...", "system"), 2000);
    }
};

window.spawnEntity = () => {
    // Add rings to scene
    const ringGeo = new THREE.TorusGeometry(20, 0.1, 16, 100);
    const ringMat = new THREE.MeshBasicMaterial({ color: 0x39ff14, wireframe: true, transparent: true, opacity: 0 });
    const ring = new THREE.Mesh(ringGeo, ringMat);
    ring.rotation.x = Math.PI / 2;
    scene.add(ring);

    gsap.to(ringMat, { opacity: 0.8, duration: 1, yoyo: true, repeat: 1, onComplete: () => scene.remove(ring) });
    gsap.to(ring.scale, { x: 0.1, y: 0.1, z: 0.1, duration: 2 });

    if (window.nexusPrint) {
        window.nexusPrint("Daemon spawned. Background listener active.", "system");
    }
};

// Side panel removed along with Sync logic
