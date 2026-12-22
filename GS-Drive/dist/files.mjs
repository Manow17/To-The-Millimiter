// Fetch that forgives a shaky connection: a failed file gets three more tries, each a little later.
export async function get(url){
 for(let wait=250;;wait*=3){
  try{const r=await fetch(url);if(r.ok)return r;throw Error(r.status+' for '+url)}
  catch(e){if(wait>2500)throw e;await new Promise(done=>setTimeout(done,wait))}
 }
}
