// What paint, glass and wet asphalt mirror: the world around the car, looked at anew while it drives. One side of the cube per
// frame, then the blurred versions for rough surfaces, always into the same texture, so no material needs to know.
// look(camera): told before every picture what is about to be looked at.
export function reflections({T,renderer,world,look,size=128}){
 const cube=new T.WebGLCubeRenderTarget(size,{type:T.HalfFloatType}),rig=new T.CubeCamera(.3,9000,cube),blur=new T.PMREMGenerator(renderer);rig.renderTarget=cube;
 let out=blur.fromCubemap(cube.texture),side=6,at=new T.Vector3(1e9,0,0);rig.coordinateSystem=renderer.coordinateSystem;rig.updateCoordinateSystem();
 const face=k=>{look(rig.children[k]);const auto=renderer.autoClear,shadows=renderer.shadowMap.autoUpdate;renderer.autoClear=true;renderer.shadowMap.autoUpdate=false;renderer.setRenderTarget(cube,k);renderer.render(world,rig.children[k]);renderer.setRenderTarget(null);renderer.autoClear=auto;renderer.shadowMap.autoUpdate=shadows};
 const finish=()=>{const auto=renderer.autoClear;out=blur.fromCubemap(cube.texture,out);renderer.autoClear=auto;renderer.setRenderTarget(null)};
 return {
  // All at once, for the first picture.
  take(p){rig.position.copy(at.copy(p));rig.updateMatrixWorld();for(let k=0;k<6;k++)face(k);finish();side=6},
  get texture(){return out.texture},
  // hide: the car itself, which must not stand in its own mirror. dome: the sky, kept round the eye.
  follow(p,hide,dome,every=9){
   if(side>=6){if(at.distanceTo(p)<every)return;at.copy(p);rig.position.copy(p);rig.updateMatrixWorld();side=0}
   const was=hide?.visible,sky=dome.position.clone();if(hide)hide.visible=false;dome.position.copy(rig.position);dome.updateMatrixWorld();face(side++);if(hide)hide.visible=was;dome.position.copy(sky);dome.updateMatrixWorld();if(side===6)finish()
  }}
}
