/* Three.js 离线内联子集入口（esbuild tree-shaking 源）
   只导出参数化立体几何所需模块，由 build/bundle_three.py 打包为 IIFE。
   three@0.188.0，MIT，见 patch/THREE_NOTICE.txt */
import {
  WebGLRenderer, Scene, PerspectiveCamera, OrthographicCamera, Group, Mesh,
  BoxGeometry, CylinderGeometry, SphereGeometry, EdgesGeometry, LineSegments,
  BufferGeometry, Float32BufferAttribute,
  MeshStandardMaterial, LineBasicMaterial,
  AmbientLight, DirectionalLight, HemisphereLight, DoubleSide
} from 'three';
import { OrbitControls } from 'three/addons/controls/OrbitControls.js';

window.__K12THREE = {
  WebGLRenderer, Scene, PerspectiveCamera, OrthographicCamera, Group, Mesh,
  BoxGeometry, CylinderGeometry, SphereGeometry, EdgesGeometry, LineSegments,
  BufferGeometry, Float32BufferAttribute,
  MeshStandardMaterial, LineBasicMaterial,
  AmbientLight, DirectionalLight, HemisphereLight, DoubleSide, OrbitControls
};
