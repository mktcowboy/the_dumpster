const fs=require('node:fs');
const urls=[
'https://www.ourismanlincoln.net/new/Lincoln/2027-Lincoln-Navigator-L-alexandria-va-b2c6d185ac18477fe6a88025c2419137.htm',
'https://www.danalincoln.com/new/Lincoln/2027-Lincoln-Navigator-Staten-Island-fbdd1ceeac18131a5dcf4e6ae6576ec8.htm'];
const strip=h=>h.replace(/<script[\s\S]*?<\/script>|<style[\s\S]*?<\/style>/gi,'').replace(/<[^>]*>/g,' ').replace(/\s+/g,' ');
function validVin(vin){const t={A:1,B:2,C:3,D:4,E:5,F:6,G:7,H:8,J:1,K:2,L:3,M:4,N:5,P:7,R:9,S:2,T:3,U:4,V:5,W:6,X:7,Y:8,Z:9},w=[8,7,6,5,4,3,2,10,0,9,8,7,6,5,4,3,2];if(!/^[A-HJ-NPR-Z0-9]{17}$/.test(vin))return false;const n=[...vin].reduce((s,c,i)=>s+(t[c]??Number(c))*w[i],0)%11;return vin[8]===(n===10?'X':String(n));}
async function get(url){const r=await fetch(url,{signal:AbortSignal.timeout(18000)});if(!r.ok)throw Error(`${r.status} ${url}`);return {url,html:await r.text(),fetched_at:new Date().toISOString()};}
async function main(){
 const listing=await get('https://www.lincolnoffranklin.com/lincoln-black-label-inventory.htm');
 const extra=[...new Set([...listing.html.matchAll(/href="([^"<>]+2027-Lincoln-Navigator[^"<>]+\.htm)/g)].map(m=>new URL(m[1],listing.url).href))];
 urls.push(...extra);
 const rows=[],sources=[];
 async function worker(){while(urls.length){const url=urls.shift();try{const p=await get(url),clean=strip(p.html),schema=[...p.html.matchAll(/<script[^>]*type=.application\/ld\+json.[^>]*>([\s\S]*?)<\/script>/g)].map(m=>JSON.parse(m[1])).find(x=>x.vehicleIdentificationNumber);
 if(!schema)throw Error('Vehicle schema absent');
 const vin=schema.vehicleIdentificationNumber;
 if(!validVin(vin)||vin[9]!=='V'||Number(schema.vehicleModelDate)!==2027||!/^Navigator(?: L)?$/.test(schema.model)||!/^Gasoline/.test(schema.fuelType))throw Error('VIN/year/model/fuel validation failed');
 let edition='',evidence='';
 if(/SpecialPackage: Lincoln Black Label[™®]? Atmospheric Special Edition/.test(clean)){edition='Atmospheric Special Edition';evidence=clean.match(/SpecialPackage: Lincoln Black Label[™®]? Atmospheric Special Edition/)[0];}
 else if(/Black Label Special Edition Package/.test(clean)&&/Black Label/.test(schema.name)){edition='Special Edition';evidence='Vehicle-specific included package list: Black Label Special Edition Package';}
 else if(/Jet Appearance Package/.test(clean)&&/Reserve/.test(schema.name)){edition='Jet Appearance';evidence='Vehicle-specific included package list: Jet Appearance Package';}
 if(!edition)continue;
 const trim=/Black Label/.test(schema.name)?'Black Label':/Reserve/.test(schema.name)?'Reserve':'Premiere';
 const feeIncluded=url.includes('ourismanlincoln'),offered=Number(schema.offers.price),fee=feeIncluded?999:null,price=offered-(fee||0);
 const drivetrain=/FourWheelDriveConfiguration/.test(schema.driveWheelConfiguration)||/Drive: 4X4|Drivetrain 4WD/.test(clean)?'4WD':/RearWheelDriveConfiguration/.test(schema.driveWheelConfiguration)?'RWD':null;
 if(!drivetrain)throw Error('Drivetrain not stated');
 const miles=Number(schema.mileageFromOdometer?.value);if(!Number.isInteger(miles)||miles<0||!Number.isFinite(price)||price<=0)throw Error('Numeric validation failed');
 const seller=schema.offers.seller,link=url,listing_id=`dealer-${vin}`;
 const note=feeIncluded?'Advertised final price includes $999 processing fee and $3,500 advertised cash incentives. Base price removes the disclosed processing fee; incentive eligibility must be confirmed.':url.includes('danalincoln')?'Dealer displays a separate $175 document fee; fee-inclusive total is not explicitly stated. Advertised final price may include dealer incentives.':'Advertised sale price includes dealer document fee and advertised cash incentives; eligibility must be confirmed.';
 const source={site:'dealer',price,price_with_fees:feeIncluded?offered:null,link,listing_id,fetched_at:p.fetched_at,fee_note:note,edition_evidence:evidence};
 const row={listing_id,title:`2027 Lincoln ${schema.model} ${trim} ${edition}`,year:2027,model:schema.model,trim,edition,drivetrain,fuel_type:'gasoline',price,mileage:miles,vin,deal_rating:'',is_hot:false,posted_date:'',city:[seller.address.addressLocality,seller.address.addressRegion].join(', '),distance:'',dealer:seller.name,site_code:'dealer',description:[schema.color,'Gasoline',drivetrain,edition,note].join(' · '),link,msrp:null,msrp_source:'',extra_sites:'',condition:'new',verified_at:p.fetched_at,source_observed_at:null,sources:[source]};
 rows.push(row);sources.push({url,fetched_at:p.fetched_at,vin,edition,edition_evidence:evidence,advertised_price:offered,mileage:miles,price_note:note});console.log({vin,edition,price,miles});
 }catch(e){console.log(String(e));}}}
 await Promise.all(Array.from({length:3},()=>worker()));
 fs.writeFileSync('boy-toy-pricer/data/navigator-2027-dealer.json',JSON.stringify({collected_at:new Date().toISOString(),coverage:'Targeted live dealer supplements explicitly identifying2027 package-equipped vehicles; not exhaustive inventory.',sources,rows},null,2)+'\n');
 console.log({records:rows.length,editions:[...new Set(rows.map(r=>r.edition))]});
}
main();
