const crypto = require('node:crypto');
const hash = s => crypto.createHash('sha256').update(s).digest('hex');
async function redis(...args) {
 const response=await fetch((process.env.UPSTASH_REDIS_REST_URL || process.env.KV_REST_API_URL),{method:'POST',headers:{Authorization:'Bearer '+(process.env.UPSTASH_REDIS_REST_TOKEN || process.env.KV_REST_API_TOKEN),'Content-Type':'application/json'},body:JSON.stringify(args)});
 if(!response.ok)throw Error('storage');
 const data=await response.json();if(data.error)throw Error('storage');return data.result;
}
module.exports=async function(req,res){
 res.setHeader('Cache-Control','no-store');
 if(!(process.env.UPSTASH_REDIS_REST_URL || process.env.KV_REST_API_URL)||!(process.env.UPSTASH_REDIS_REST_TOKEN || process.env.KV_REST_API_TOKEN))return res.status(503).json({error:'Storage not configured'});
 try{
 const b=typeof req.body==='string'?JSON.parse(req.body):req.body||{};
 const action=req.method==='GET'?req.query.action:b.action;
 const id=req.method==='GET'?req.query.id:b.id;
 if(action==='admin'){
  const secret=process.env.PN_ADMIN_PASSWORD;
  const supplied=String(req.headers.authorization||'').replace(/^Bearer /,'');
  if(req.method!=='POST'||!secret||secret.length<24||!crypto.timingSafeEqual(Buffer.from(hash(secret)),Buffer.from(hash(supplied))))return res.status(401).json({error:'Unauthorized'});
  const entries=await redis('LRANGE','pn:feedback',0,99);
  return res.json({feedback:entries.map(x=>JSON.parse(x)),clicks:Number(await redis('GET','pn:total')||0)});
 }
 if(action==='stats'&&req.method==='GET'&&typeof id==='string'&&id.length<=500){
  const values=await redis('HMGET','pn:project:'+hash(id),'clicks','sum','votes');
  return res.json({clicks:Number(values[0]||0),average:values[2]?Number(values[1])/Number(values[2]):null,votes:Number(values[2]||0)});
 }
 if(req.method!=='POST')return res.status(405).json({error:'Method'});
 if(!['click','rate','feedback'].includes(action))return res.status(400).json({error:'Invalid action'});
 const ip=String(req.headers['x-real-ip']||req.headers['x-forwarded-for']||'unknown').split(',')[0];
 const rateKey='pn:limit:'+hash(ip+':'+action);
 const allowed=await redis('EVAL',"local n=redis.call('INCR',KEYS[1]); if n==1 then redis.call('EXPIRE',KEYS[1],3600) end; return n",1,rateKey);
 if(allowed>(action==='click'?100:10))return res.status(429).json({error:'Rate limit'});
 if(action==='feedback'){
  if(typeof b.message!=='string'||b.message.trim().length<5||b.message.length>1500)return res.status(400).json({error:'Invalid message'});
  await redis('EVAL',"redis.call('LPUSH',KEYS[1],ARGV[1]); redis.call('LTRIM',KEYS[1],0,499); return 1",1,'pn:feedback',JSON.stringify({message:b.message.trim(),date:new Date().toISOString()}));
 }else{
  if(typeof id!=='string'||id.length<1||id.length>500)return res.status(400).json({error:'Invalid project'});
  const key='pn:project:'+hash(id);
  if(action==='click')await redis('EVAL',"redis.call('HINCRBY',KEYS[1],'clicks',1); redis.call('INCR',KEYS[2]); return 1",2,key,'pn:total');
  else{
   if(!Number.isInteger(b.rating)||b.rating<1||b.rating>5)return res.status(400).json({error:'Invalid rating'});
   const voted=await redis('EVAL',"if redis.call('SET',KEYS[2],'1','NX','EX',86400) then redis.call('HINCRBY',KEYS[1],'sum',ARGV[1]); redis.call('HINCRBY',KEYS[1],'votes',1); return 1 end; return 0",2,key,'pn:vote:'+hash(ip+id),b.rating);
   if(!voted)return res.status(409).json({error:'Already rated today'});
  }
 }
 return res.json({ok:true});
 }catch(e){return res.status(503).json({error:'Service unavailable'});}
};