(() => {
  'use strict';
  const canvas = document.getElementById('graph');
  const ctx = canvas.getContext('2d');
  const figure = canvas.closest('figure');
  if (!ctx) {
    const image = document.createElement('img');
    image.src = 'assets/torus.svg';
    image.alt = 'A toroidal graph with highlighted vertices';
    image.className = 'graph-still';
    canvas.replaceWith(image);
    return;
  }

  const tau = Math.PI * 2;
  const points = [];
  const rods = [];
  const rings = 22, sides = 7;
  const index = (i, j) => ((i + rings) % rings) * sides + (j + sides) % sides;
  const highlighted = new Set([6, 14, 15, 22, 27, 35, 40, 50, 54, 56, 70, 78, 92, 102, 106, 119, 121, 142, 147]);

  // Stagger successive polygons by half a side to triangulate the torus.
  for (let i = 0; i < rings; i++) {
    const u = tau * i / rings;
    for (let j = 0; j < sides; j++) {
      const v = tau * (j + (i % 2) * .5) / sides + 0.4888;
      const r = 1 + .362 * Math.cos(v);
      const k = index(i, j);
      points.push([r * Math.cos(u), r * Math.sin(u), .362 * Math.sin(v)]);
      rods.push([k, index(i, j + 1)], [k, index(i + 1, j)], [k, index(i + 1, j + (i % 2 ? 1 : -1))]);
    }
  }

  // Unit quaternions keep free rotation stable across long drags.
  const spin = (angle, x, y, z) => {
    const s = Math.sin(angle * .5);
    return [Math.cos(angle * .5), s*x, s*y, s*z];
  };
  const combine = ([a,b,c,d],[p,q,r,s]) => [
    a*p-b*q-c*r-d*s, a*q+b*p+c*s-d*r, a*r-b*s+c*p+d*q, a*s+b*r-c*q+d*p
  ];
  const initial = combine(spin(-0.4453, 0,0,1), combine(spin(0.9603, 1,0,0), spin(0.3561, 0,0,1)));
  let rotation = initial;
  let width, height;

  function rotate(dx, dy) {
    const length = Math.hypot(dx, dy);
    if (!length) return;
    const q = combine(spin(length, -dy/length,dx/length,0), rotation);
    const norm = Math.hypot(...q);
    rotation = q.map(n => n/norm);
    draw();
  }

  function project([x,y,z], n) {
    const [a,b,c,d] = rotation;
    const l = 2*(c*z-d*y), m = 2*(d*x-b*z), k = 2*(b*y-c*x);
    const X = x + a*l + c*k - d*m;
    const Y = y + a*m + d*l - b*k;
    const Z = z + a*k + b*m - c*l;
    const scale = 7.2 / (7.2 - Z);
    return {x: X*scale, y: Y*scale, z: Z, scale, hot: highlighted.has(n)};
  }

  function draw() {
    if (!width || !height) return;
    ctx.clearRect(0,0,width,height);
    const projected = points.map(project);
    const xs = projected.map(p => p.x), ys = projected.map(p => p.y);
    const x1 = Math.min(...xs), x2 = Math.max(...xs);
    const y1 = Math.min(...ys), y2 = Math.max(...ys);
    // Keep the complete structure in frame even when viewed face-on.
    const unit = Math.min(width * .94 / 2.72, height * .872 / (y2-y1));
    const cx = width * .5 - (x2+x1)*unit*.5;
    const cy = height * .464 - (y2+y1)*unit*.5;
    const size = Math.min(width / 655, height / 494);
    const line = Math.max(.69, size);
    const node = Math.max(.52, size);
    for (const p of projected) {
      p.x = cx + p.x * unit;
      p.y = cy + p.y * unit;
      const depth = (p.z+1.36) / 2.72;
      p.depth = depth;
      p.r = (p.hot ? 9.2 : 6.1) * node * p.scale * (.65 + depth * .74);
    }

    ctx.save();
    ctx.translate(width*.492, height*.957);
    ctx.scale(width*.37, height*.048);
    const shadow = ctx.createRadialGradient(0,0,0,0,0,1);
    shadow.addColorStop(0,'rgba(132,75,239,.21)');
    shadow.addColorStop(.54,'rgba(119,71,207,.085)');
    shadow.addColorStop(1,'rgba(92,54,177,0)');
    ctx.fillStyle = shadow;
    ctx.fillRect(-1,-1,2,2);
    ctx.restore();

    const objects = rods.map(([i,j]) => {
      const p = projected[i], q = projected[j];
      return {p,q,z:(p.z+q.z)*.5-.016};
    });
    for (const p of projected) objects.push({p,z:p.z});
    objects.sort((a,b) => a.z-b.z);

    for (const {p,q} of objects) {
      if (q) {
        const dx=q.x-p.x, dy=q.y-p.y, len=Math.hypot(dx,dy);
        if (len <= p.r+q.r) continue;
        const depth = (p.depth+q.depth)*.5;
        ctx.strokeStyle = 'rgba(204,194,236,' + (.105+.75*Math.pow(depth,1.3)) + ')';
        ctx.lineWidth = (.78 + depth*1.23) * line;
        ctx.beginPath();
        ctx.moveTo(p.x+dx/len*(p.r-.5), p.y+dy/len*(p.r-.5));
        ctx.lineTo(q.x-dx/len*(q.r-.5), q.y-dy/len*(q.r-.5));
        ctx.stroke();
      } else {
        const {x,y,r,depth,hot} = p;
        const sphere = ctx.createRadialGradient(x-r*.35,y-r*.46,r*.03,x,y,r);
        if (hot) {
          const halo = ctx.createRadialGradient(x,y,r*.78,x,y,r*2.9);
          halo.addColorStop(0,'rgba(150,91,255,'+(.28*depth+.08)+')');
          halo.addColorStop(1,'rgba(124,56,255,0)');
          ctx.fillStyle = halo;
          ctx.fillRect(x-3*r,y-3*r,6*r,6*r);
          sphere.addColorStop(0, '#f0ddff');
          sphere.addColorStop(.36, '#c3a2ff');
          sphere.addColorStop(.73, '#995bff');
          sphere.addColorStop(1, '#733ae2');
        } else {
          sphere.addColorStop(0,'#ffffff');
          sphere.addColorStop(.35,'#ebeaf5');
          sphere.addColorStop(.77,'#aba9c5');
          sphere.addColorStop(1,'#797992');
        }
        ctx.fillStyle = sphere;
        ctx.beginPath();
        ctx.arc(x,y,r,0,tau);
        ctx.fill();
        if (depth < .61) {
          ctx.fillStyle = 'rgba(15,15,21,' + (.61-depth)*1.08 + ')';
          ctx.fill();
        }
      }
    }
  }

  function resize() {
    const rect = canvas.getBoundingClientRect();
    const dpr = Math.min(Math.max(1.5, devicePixelRatio), 3);
    width = rect.width;
    height = rect.height;
    canvas.width = Math.round(width*dpr);
    canvas.height = Math.round(height*dpr);
    ctx.setTransform(dpr,0,0,dpr,0,0);
    draw();
  }
  resize();
  new ResizeObserver(resize).observe(canvas);
  figure.classList.add('ready');

  let drag = null, frame = 0, vx = 0, vy = 0;
  const motion = matchMedia('(prefers-reduced-motion: reduce)');
  const stop = () => {
    cancelAnimationFrame(frame);
    vx = vy = 0;
  };
  function coast() {
    vx *= .91;
    vy *= .91;
    if (Math.hypot(vx,vy) < .00045 || motion.matches) return;
    rotate(vx,vy);
    frame = requestAnimationFrame(coast);
  }
  canvas.addEventListener('pointerdown', event => {
    if (!event.isPrimary || event.button !== 0) return;
    stop();
    drag = {x:event.clientX,y:event.clientY,time:event.timeStamp,id:event.pointerId};
    canvas.setPointerCapture(event.pointerId);
  });
  canvas.addEventListener('pointermove', event => {
    if (event.pointerId !== drag?.id) return;
    const speed = 4.2 / width, dt = Math.max(8,event.timeStamp - drag.time);
    const dx = (event.clientX-drag.x)*speed, dy = (event.clientY-drag.y)*speed;
    vx = .4*vx + .6*Math.max(-.08, Math.min(.08, dx*16/dt));
    vy = .4*vy + .6*Math.max(-.08, Math.min(.08, dy*16/dt));
    drag.x = event.clientX;
    drag.y = event.clientY;
    drag.time = event.timeStamp;
    rotate(dx,dy);
  });
  canvas.addEventListener('pointerup', event => {
    if (event.pointerId !== drag?.id) return;
    if (event.timeStamp - drag.time < 70 && !motion.matches) frame = requestAnimationFrame(coast);
    drag = null;
  });
  canvas.addEventListener('lostpointercapture', () => { drag = null; });
  canvas.addEventListener('keydown', event => {
    const step = event.shiftKey ? .45 : .16;
    const delta = {ArrowLeft:[-step,0],ArrowRight:[step,0],ArrowDown:[0,step],ArrowUp:[0,-step]};
    if (event.key === 'Home' || event.key in delta) {
      stop();
      event.preventDefault();
      if (event.key === 'Home') { rotation = initial; draw(); }
      else rotate(...delta[event.key]);
    }
  });
  canvas.addEventListener('dblclick', () => { stop(); rotation = initial; draw(); });
})();
