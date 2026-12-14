import React,{useEffect,useState} from 'react';
import {Mountain, Compass, Waves, Users, Hotel, Phone, Mail, MessageCircle, Menu, Search, ShieldCheck, MapPin, CalendarDays, ArrowRight, X} from 'lucide-react';
import {QRCodeSVG} from 'qrcode.react';
const API=import.meta.env.VITE_API_URL||'http://localhost:8000';
const categories=[['all','All experiences'],['trekking','Trekking'],['birding','Bird watching'],['pilgrimage','Pilgrimage'],['non_trekking','Explore & sightseeing'],['boating','Boating']];
const OFFICIAL_YATRA_REGISTRATION_URL='https://registrationandtouristcare.uk.gov.in/signin.php';
const UTTARASTAYS_HOMESTAY_URL='https://uttarastays.com/property-list';
const UPI_ID='chandrap.tiwari08@okicici';
const HOMESTAY_DESTINATIONS=[
 {slug:'haridwar',name:'Haridwar',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_175051_1_Har_ki_Pauri.jpg'},
 {slug:'nainital',name:'Nainital',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_1844_1_Water_sports.jpg'},
 {slug:'pauri-garhwal',name:'Pauri Garhwal',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_18243_1_Body_copy_Pic_shutterstock_1393434368_0.jpg'},
 {slug:'pithoragarh',name:'Pithoragarh',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_181048_1_Chandak.jpg'},
 {slug:'rudraprayag',name:'Rudraprayag',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_181658_1_Sangam.jpg'},
 {slug:'tehri-garhwal',name:'Tehri Garhwal',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_18215_1_2018031656.jpg'},
 {slug:'udham-singh-nagar',name:'Udham Singh Nagar',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_18233_1_Nanakmatta_Sahib.jpg'},
 {slug:'uttarkashi',name:'Uttarkashi',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_18240_1_Camping.jpg'},
 {slug:'almora',name:'Almora',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_133147_1_Bright_End_Corner.jpg'},
 {slug:'bageshwar',name:'Bageshwar',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_13348_1_Gauri_Udiyar.jpg'},
 {slug:'chamoli',name:'Chamoli',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_174435_1_attraction_for_Chamoli.jpg'},
 {slug:'champawat',name:'Champawat',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_174613_1_Pancheshwar.jpg'},
 {slug:'dehradun',name:'Dehradun',image:'https://static-ethics.sgp1.cdn.digitaloceanspaces.com/utdb/hs/HomePageSection/ExploreDestination/HomePage/2024815_174854_1_Khalanga_War_Memorial.jpg'}
];
const vehicles=[{type:'5_seater',capacity:4,rate:900,models:['Maruti Dzire','Hyundai Aura','Similar sedan taxi']},{type:'7_seater',capacity:6,rate:1100,models:['Toyota Innova','Toyota Innova Crysta','Maruti Ertiga','Toyota Rumion']},{type:'10_seater',capacity:9,rate:1500,models:['Force Traveller (10-seater)','Force Urbania (10-seater)']},{type:'16_seater',capacity:15,rate:1500,models:['Force Traveller (16-seater)','Force Urbania (16-seater)']}];
function money(n){return '₹'+Number(n||0).toLocaleString('en-IN')}
function formatApiError(detail,fallback='Request failed'){
 if(typeof detail==='string')return detail;
 if(Array.isArray(detail))return detail.map(item=>{
  if(typeof item==='string')return item;
  const message=typeof item?.msg==='string'?item.msg:typeof item?.message==='string'?item.message:JSON.stringify(item);
  const location=Array.isArray(item?.loc)?item.loc.filter(part=>part!=='body').join(' → '):'';
  return location?`${location}: ${message}`:message;
 }).join('; ')||fallback;
 if(detail&&typeof detail==='object'){
  if(typeof detail.msg==='string')return detail.msg;
  if(typeof detail.message==='string')return detail.message;
  return JSON.stringify(detail);
 }
 return fallback;
}
function errorMessage(error,fallback='Request failed'){
 return error instanceof Error&&typeof error.message==='string'?error.message:formatApiError(error,fallback);
}
function accommodationLinks(district){
 const destination=HOMESTAY_DESTINATIONS.find(item=>item.name.toLowerCase()===String(district||'').toLowerCase());
 return {
  hotel:`https://www.google.com/maps/search/?api=1&query=${encodeURIComponent(`hotels in ${district}, Uttarakhand`)}`,
  homestay:destination?`${UTTARASTAYS_HOMESTAY_URL}/${destination.slug}`:UTTARASTAYS_HOMESTAY_URL,
 };
}
function UpiPaymentPanel({booking,email}){
 const [transactionReference,setTransactionReference]=useState('');
 const [paymentType,setPaymentType]=useState('advance');
 const [submitted,setSubmitted]=useState(false);
 const [submitting,setSubmitting]=useState(false);
 const [error,setError]=useState('');
 useEffect(()=>{setTransactionReference('');setPaymentType('advance');setSubmitted(false);setSubmitting(false);setError('')},[booking?.reference]);
 const outstandingAmount=Math.max(0,Number(booking.balance_amount??booking.total_amount));
 const fullPaymentAmount=Number(booking.paid_amount)>0?outstandingAmount:Number(booking.total_amount);
 const paymentAmount=paymentType==='full'
  ?fullPaymentAmount
  :Math.min(Number(booking.advance_amount),outstandingAmount);
 const paymentReference=`PAY-${booking.reference}-${paymentType.toUpperCase()}`;
 const upiLink=`upi://pay?pa=${encodeURIComponent(UPI_ID)}&pn=${encodeURIComponent('Explore Uttarakhand')}&am=${paymentAmount}&cu=INR&tn=${encodeURIComponent(paymentReference)}&tr=${encodeURIComponent(paymentReference)}`;
 async function submit(event){
  event.preventDefault();
  setSubmitting(true);
  setError('');
  try{
   const response=await fetch(API+'/api/payments/manual-upi-submit',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({reference:booking.reference,email,transaction_reference:transactionReference,payment_type:paymentType})});
   const result=await response.json();
   if(!response.ok)throw Error(formatApiError(result.detail,'Could not submit UPI payment reference'));
   setSubmitted(true);
  }catch(exception){setError(errorMessage(exception,'Could not submit UPI payment reference'))}
  finally{setSubmitting(false)}
 }
 return <div className="upi-payment">
  <h3>Pay by UPI</h3>
  <fieldset className="upi-payment-options">
   <legend>Choose how much to pay</legend>
   <label><input type="radio" name={`upi-payment-${booking.reference}`} value="advance" checked={paymentType==='advance'} onChange={()=>setPaymentType('advance')}/><span><b>Pay advance · {money(Math.min(Number(booking.advance_amount),outstandingAmount))}</b><small>Reserve your trip and pay the remaining balance later.</small></span></label>
   <label><input type="radio" name={`upi-payment-${booking.reference}`} value="full" checked={paymentType==='full'} onChange={()=>setPaymentType('full')}/><span><b>{Number(booking.paid_amount)>0?'Pay remaining balance':'Pay full amount'} · {money(fullPaymentAmount)}</b><small>Pay the full outstanding amount now.</small></span></label>
  </fieldset>
  <p>Pay exactly <b>{money(paymentAmount)}</b>. The QR code and UPI link are updated for this amount.</p>
  <div className="upi-dynamic-qr"><QRCodeSVG value={upiLink} size={220} level="M" includeMargin role="img" aria-label={`UPI QR code for ${money(paymentAmount)}`}/></div>
  <p><b>UPI ID:</b> {UPI_ID}</p>
  <p className="upi-payment-ref"><b>Payment reference (auto-generated):</b><br/>{paymentReference}<br/><small>Add it to the UPI payment note if your app allows.</small></p>
  <a className="secondary upi-open" href={upiLink}>Open UPI app with amount</a>
  {submitted?<p className="upi-pending" role="status">Bank UTR submitted. Your booking stays pending until we verify the transfer.</p>:<form onSubmit={submit}>
   <label>UPI transaction ID / UTR<input required minLength="6" maxLength="100" autoComplete="off" value={transactionReference} onChange={event=>setTransactionReference(event.target.value)}/></label>
   {error&&<p className="winter-error" role="alert">{error}</p>}
   <button className="primary full" disabled={submitting}>{submitting?'Submitting…':'Submit payment reference'}</button>
  </form>}
  <small className="muted">Your UPI app/bank generates the actual UTR only after payment; this site cannot create or detect it without a payment provider. Enter that UTR above. We verify the transfer against our account before confirming your booking.</small>
 </div>
}
function WhatsAppFields({form,setForm,emailNotificationsEnabled,whatsappNotificationsEnabled}){
 return <fieldset className="whatsapp-fields">
  <legend>Trip notifications</legend>
  <label className="consent"><input type="checkbox" checked={form.whatsapp_same_as_phone} onChange={event=>setForm({...form,whatsapp_same_as_phone:event.target.checked,whatsapp_number:event.target.checked?form.phone:''})}/>This is my WhatsApp number (use my phone above)</label>
  {!form.whatsapp_same_as_phone&&<label>WhatsApp number (include country code)<input type="tel" maxLength="30" value={form.whatsapp_number} onChange={event=>setForm({...form,whatsapp_number:event.target.value})}/></label>}
  <label className="consent"><input type="checkbox" checked={form.whatsapp_updates} onChange={event=>setForm({...form,whatsapp_updates:event.target.checked})}/>I agree to receive booking and tour updates on WhatsApp</label>
  <small className="muted">Email updates: {emailNotificationsEnabled?'enabled':'not configured'}. WhatsApp updates: {whatsappNotificationsEnabled?'enabled':'not configured'}.</small>
 </fieldset>
}
function AccommodationLinks({district,stayType,requirements=''}){
 if(!district||stayType==='none')return null;
 const links=accommodationLinks(district);
 return <div className="stay-links">
  <span>Explore {stayType==='hotel'?'hotels':stayType==='homestay'?'homestays':'hotels and homestays'} near {district}</span>
  {(stayType==='hotel'||stayType==='either')&&<a href={links.hotel} target="_blank" rel="noopener noreferrer">Hotels near {district} <ArrowRight size={14}/></a>}
  {(stayType==='homestay'||stayType==='either')&&<a href={links.homestay} target="_blank" rel="noopener noreferrer">Homestays in {district} <ArrowRight size={14}/></a>}
  {requirements&&<small>Your stay request: {requirements}</small>}
  <small>Listings, availability and reservations are provided by the linked services.</small>
 </div>
}
function AccommodationFields({form,setForm,district}){
 return <div className="accommodation-fields">
  <label>Accommodation needed?
   <select value={form.stay_type} onChange={event=>setForm({...form,stay_type:event.target.value})}>
    <option value="either">Hotel or homestay</option><option value="hotel">Hotel</option><option value="homestay">Homestay</option><option value="none">No accommodation needed</option>
   </select>
  </label>
  {form.stay_type!=='none'&&<label>Stay requirements (budget, room or other needs)
   <input maxLength="500" value={form.stay_requirements} onChange={event=>setForm({...form,stay_requirements:event.target.value})} placeholder="For example: family room, up to ₹3,000/night"/>
  </label>}
  <AccommodationLinks district={district} stayType={form.stay_type} requirements={form.stay_requirements}/>
 </div>
}
function TripRecords({trips}){return <div className="panel tablewrap trip-records" id="trip-records"><div className="tabletitle"><h2>Trip catalogue</h2><span>{trips.length} verified trips</span></div><p className="muted">Published destination records saved in the database.</p><table><thead><tr><th>Trip</th><th>Area</th><th>Category</th><th>Market reference</th><th>Rate / person</th><th>Duration</th><th>Difficulty</th><th>Altitude</th><th>Best season</th></tr></thead><tbody>{trips.map(trip=><tr key={trip.id}><td><b>{trip.name}</b><br/><small>{trip.description}</small></td><td>{trip.district}</td><td>{trip.category.replace('_',' ')}</td><td>{trip.market_price_per_person?<b>{money(trip.market_price_per_person)}</b>:'—'}</td><td>{money(trip.price_per_person)}</td><td>{trip.duration_days} days</td><td>{trip.difficulty}</td><td>{trip.altitude_m?`${trip.altitude_m.toLocaleString('en-IN')} m`:'—'}</td><td>{trip.best_season}</td></tr>)}</tbody></table></div>}
function WinterTreksSection({offers,onSelect}){
 const groupedOffers=offers.reduce((groups,offer)=>{
  const location=offer.pickup_from||'Other locations';
  if(!groups[location])groups[location]=[];
  groups[location].push(offer);
  return groups;
 },{});
 return <section className="winter-section" id="winter-treks">
  <div className="sectionhead"><span className="eyebrow">SEASONAL DEPARTURES</span><h2>Winter treks 2026–27</h2><p>Choose a trek by its pickup location and travel date. Seasonal per-person rates are before 5% GST; regular catalogue rates remain available outside this offer. Confirm trail conditions and departure details before booking.</p></div>
  {Object.entries(groupedOffers).map(([location,locationOffers])=><div className="winter-location-group" key={location}>
   <div className="winter-location-heading"><div><span className="eyebrow">PICKUP LOCATION</span><h3>{location}</h3></div><span>{locationOffers.length} {locationOffers.length===1?'trek':'treks'}</span></div>
   <div className="winter-grid">{locationOffers.map(offer=>{
   const saving=offer.reference_price_per_person-offer.price_per_person;
   const savingPercent=Math.round(saving/offer.reference_price_per_person*100);
   return <article className="winter-card" key={offer.id}>
    <div className="winter-cardtop"><span>WINTER {offer.season_label}</span><span>{offer.difficulty}</span></div>
    <h3>{offer.name}</h3>
    <p className="winter-best">{offer.best_for}</p>
    <div className="winter-facts">
     <span><b>{offer.duration_days} D / {offer.nights} N</b><small>Duration</small></span>
     <span><b>{Number(offer.altitude_ft).toLocaleString('en-IN')} ft</b><small>Highest point</small></span>
     <span><b>{offer.distance_km} km</b><small>Route distance</small></span>
     <span><b>{offer.pickup_from}</b><small>Pickup town</small></span>
     <span><b>{offer.best_months}</b><small>Suggested months</small></span>
     <span><b>{offer.group_size} people</b><small>Typical group</small></span>
    </div>
    <div className="winter-price">
     <div><s>{money(offer.reference_price_per_person)}</s><b>{money(offer.price_per_person)}</b><small>per person, before 5% GST</small></div>
     <span>Save {money(saving)} ({savingPercent}%)</span>
    </div>
    <a className="primary winter-book" href={offer.detail_url} onClick={event=>{event.preventDefault();onSelect(offer)}}>View details &amp; choose dates <ArrowRight size={16}/></a>
   </article>
  })}</div>
  </div>)}
  <div className="winter-table-wrap">
   <p className="muted">Compare route details and seasonal prices. Swipe horizontally on smaller screens.</p>
   <table className="winter-table"><thead><tr><th>Trek</th><th>Days / nights</th><th>Altitude</th><th>Distance</th><th>Level</th><th>Suggested months</th><th>Pickup</th><th>Group</th><th>Rate before GST</th></tr></thead>
    <tbody>{offers.map(offer=><tr key={offer.id}><td>{offer.name}</td><td>{offer.duration_days} D / {offer.nights} N</td><td>{Number(offer.altitude_ft).toLocaleString('en-IN')} ft</td><td>{offer.distance_km} km</td><td>{offer.difficulty}</td><td>{offer.best_months}</td><td>{offer.pickup_from}</td><td>{offer.group_size}</td><td><s>{money(offer.reference_price_per_person)}</s><br/><b>{money(offer.price_per_person)}</b></td></tr>)}</tbody>
   </table>
  </div>
 </section>
}

function HomestaysSection({onSelect}){
 return <section className="homestay-section" id="homestays">
  <div className="sectionhead"><span className="eyebrow">STAYS ACROSS UTTARAKHAND</span><h2>Explore homestays by destination</h2><p>Choose a district to see its local guide and open the matching live homestay listings. Property details, rates, availability and booking are provided by the directory.</p></div>
  <div className="homestay-grid">{HOMESTAY_DESTINATIONS.map(destination=><article className="homestay-card" key={destination.slug}>
   <img src={destination.image} alt={`${destination.name} destination`} loading="lazy"/>
   <div><span className="eyebrow">HOMESTAYS</span><h3>{destination.name}</h3><a href={`/homestays/${destination.slug}`} onClick={event=>{event.preventDefault();onSelect(destination)}}>Homestay details <ArrowRight size={15}/></a></div>
  </article>)}</div>
 </section>
}

function HomestayDetails({destination,onBack}){
 const liveUrl=`${UTTARASTAYS_HOMESTAY_URL}/${destination.slug}`;
 return <main className="homestay-detail">
  <a className="homestay-back" href="/#homestays" onClick={event=>{event.preventDefault();onBack()}}>← All homestay destinations</a>
  <div className="homestay-detail-card">
   <img src={destination.image} alt={`${destination.name} destination`} />
   <div className="homestay-detail-copy"><span className="eyebrow">UTTARAKHAND HOMESTAYS</span><h1>Homestays in {destination.name}</h1><p>Explore homestay listings for {destination.name}. Open the live destination page to check current properties, stay details, prices, dates and booking availability.</p><div className="homestay-live-note"><Hotel size={19}/><span><b>Live listing details</b><small>Property information and availability are maintained by Uttarastays.</small></span></div><a className="primary" href={liveUrl} target="_blank" rel="noopener noreferrer">View live homestays in {destination.name} <ArrowRight size={16}/></a></div>
  </div>
 </main>
}

function WinterBookingModal({offer,booking,onClose,onSubmit,config}){
 const initialForm={customer_name:'',email:'',phone:'',whatsapp_number:'',whatsapp_same_as_phone:true,whatsapp_updates:false,travel_date:'',adults:2,children:0,stay_type:'either',stay_requirements:'',hotel_preference:'',requirements:'',vehicle_required:false,vehicle_arrangement:'none',pickup_location:'Delhi/NCR',vehicle_type:'none',vehicle_model:'',vehicle_rate_per_person:0,return_trip:false};
 const [form,setForm]=useState(initialForm);
 const [error,setError]=useState('');
 useEffect(()=>{if(offer){setForm(initialForm);setError('')}},[offer?.id]);
 if(!offer)return null;
 const passengerCount=Number(form.adults)+Number(form.children);
 const availableVehicles=vehicles.filter(vehicle=>vehicle.capacity>=passengerCount);
 const tripAmount=offer.price_per_person*passengerCount;
 const gstAmount=Math.ceil(tripAmount*0.05);
 const pickupTotal=form.vehicle_required?form.vehicle_rate_per_person*passengerCount*(form.return_trip?2:1):0;
 const total=tripAmount+gstAmount+pickupTotal;
 const today=new Date().toISOString().slice(0,10);
 const minDate=offer.season_start>today?offer.season_start:today;
 function updateCount(field,value){
  setForm(current=>{
   const next={...current,[field]:Number(value)};
   const count=next.adults+next.children;
   const allowed=vehicles.find(vehicle=>vehicle.capacity>=count);
   const currentVehicle=vehicles.find(vehicle=>vehicle.type===next.vehicle_type);
   if(next.vehicle_required&&allowed&&(!currentVehicle||currentVehicle.capacity<count)){
    next.vehicle_type=allowed.type;
    next.vehicle_model=allowed.models[0];
    next.vehicle_rate_per_person=next.vehicle_arrangement==='company'?allowed.rate:0;
   }
   return next;
  });
 }
 function submit(event){
  event.preventDefault();
  if(form.vehicle_required&&passengerCount>15){setError('Vehicle options are available for groups up to 15 passengers.');return}
  setError('');
  onSubmit(form);
 }
 return <div className="modalback" onClick={onClose}><div className="modal winter-modal" onClick={event=>event.stopPropagation()}>
  <button className="close" onClick={onClose} aria-label="Close winter trek booking"><X/></button>
  {!booking?<><span className="eyebrow">WINTER {offer.season_label}</span><h2>{offer.name}</h2>
   <p className="muted">{offer.duration_days} days / {offer.nights} nights · {Number(offer.altitude_ft).toLocaleString('en-IN')} ft · {offer.distance_km} km · Pickup from {offer.pickup_from}</p>
   <p className="muted">Suggested months: {offer.best_months}. Season dates: {offer.season_start} to {offer.season_end}. Trip rates are before 5% GST.</p>
   <form onSubmit={submit} className="bookingform">
    <div className="twocol"><label>Full name<input required minLength="2" maxLength="160" value={form.customer_name} onChange={event=>setForm({...form,customer_name:event.target.value})}/></label><label>Phone (add country code for WhatsApp)<input required type="tel" minLength="8" maxLength="30" value={form.phone} onChange={event=>setForm({...form,phone:event.target.value})}/></label></div>
    <label>Email address<input required type="email" value={form.email} onChange={event=>setForm({...form,email:event.target.value})}/></label>
    <WhatsAppFields form={form} setForm={setForm} emailNotificationsEnabled={config.email_notifications_enabled} whatsappNotificationsEnabled={config.whatsapp_notifications_enabled}/>
    <div className="twocol"><label>Winter travel date<input required type="date" min={minDate} max={offer.season_end} value={form.travel_date} onChange={event=>setForm({...form,travel_date:event.target.value})}/></label><label>Adults<input type="number" min="1" max="30" value={form.adults} onChange={event=>updateCount('adults',event.target.value)}/></label></div>
    <label>Children<input type="number" min="0" max="30" value={form.children} onChange={event=>updateCount('children',event.target.value)}/></label>
    <AccommodationFields form={form} setForm={setForm} district={offer.district}/>
    <label>Vehicle required?<select value={form.vehicle_required?'yes':'no'} onChange={event=>{
     const required=event.target.value==='yes';
     const vehicle=vehicles.find(item=>item.capacity>=passengerCount);
     setForm({...form,vehicle_required:required,vehicle_arrangement:required?'company':'none',vehicle_type:required&&vehicle?vehicle.type:'none',vehicle_model:required&&vehicle?vehicle.models[0]:'',vehicle_rate_per_person:required&&vehicle?vehicle.rate:0,return_trip:false});
    }}><option value="no">No</option><option value="yes">Yes</option></select></label>
    {form.vehicle_required?<><div className="twocol"><label>Vehicle arrangement<select value={form.vehicle_arrangement} onChange={event=>{
     const arrangement=event.target.value;
     const vehicle=vehicles.find(item=>item.type===form.vehicle_type);
     setForm({...form,vehicle_arrangement:arrangement,vehicle_rate_per_person:arrangement==='company'&&vehicle?vehicle.rate:0});
    }}><option value="company">Company arranged</option><option value="self_arranged">I'll self-arrange</option></select></label><label>Pickup location<select value={form.pickup_location} onChange={event=>setForm({...form,pickup_location:event.target.value})}><option>Delhi/NCR</option><option>Gurugram</option></select></label></div>
     <div className="twocol"><label>Preferred vehicle<select value={`${form.vehicle_type}|${form.vehicle_model}`} onChange={event=>{
      const [type,model]=event.target.value.split('|');
      const vehicle=vehicles.find(item=>item.type===type);
      setForm({...form,vehicle_type:type,vehicle_model:model,vehicle_rate_per_person:form.vehicle_arrangement==='company'?vehicle.rate:0});
     }}>{availableVehicles.map(vehicle=><optgroup key={vehicle.type} label={`${vehicle.type.replace('_',' ')} · max ${vehicle.capacity} passengers`}>{vehicle.models.map(model=><option key={model} value={`${vehicle.type}|${model}`}>{model} · {form.vehicle_arrangement==='company'?money(vehicle.rate)+' / person':'self-arranged'}</option>)}</optgroup>)}</select></label><label>Journey<select value={form.return_trip?'return':'one_way'} onChange={event=>setForm({...form,return_trip:event.target.value==='return'})}><option value="one_way">One way</option><option value="return">Return (double transport charge)</option></select></label></div>
    </>:<p className="muted">No vehicle required.</p>}
    <label>Special requirements<textarea maxLength="3000" value={form.requirements} onChange={event=>setForm({...form,requirements:event.target.value})}/></label>
    {error&&<p className="winter-error" role="alert">{error}</p>}
    <div className="pricebox"><span>Winter trek ({money(offer.price_per_person)} × {passengerCount})</span><b>{money(tripAmount)}</b><span>GST at 5% on trek package</span><b>{money(gstAmount)}</b>{form.vehicle_required&&<><span>Pickup and vehicle</span><b>{money(pickupTotal)}</b></>}<span>Estimated total</span><b>{money(total)}</b></div>
    <button className="primary full">Create winter booking request <ArrowRight size={16}/></button>
   </form>
  </>:<div className="paymentbox"><div className="successicon"><ShieldCheck/></div><h2>Winter booking request created</h2><p>Reference: <b>{booking.reference}</b></p><p className="muted">{form.customer_name} · {form.email} · {form.phone}</p><p className="muted">{booking.winter_trek_name} · Winter {booking.winter_season} · {form.travel_date}</p><AccommodationLinks district={offer.district} stayType={form.stay_type} requirements={form.stay_requirements}/>
   <div className="pricebox"><span>Winter trek package</span><b>{money(booking.trip_amount)}</b><span>GST at 5%</span><b>{money(booking.gst_amount)}</b>{booking.vehicle_required&&<><span>Pickup total</span><b>{money(booking.pickup_total)}</b></>}<span>Total estimate</span><b>{money(booking.total_amount)}</b><span>Advance ({booking.advance_percent}%)</span><b>{money(booking.advance_amount)}</b><span>Balance payable later</span><b>{money(booking.balance_amount)}</b></div>
   <UpiPaymentPanel booking={booking} email={form.email}/>
  </div>}
 </div></div>
}

function TripBookingModal({trip,trips=[],booking,form,setForm,onClose,onSubmit,passengerCount,availableVehicles,onPassengerCountChange,config}){
 const [error,setError]=useState('');
 useEffect(()=>{setError('')},[trip?.id]);
 if(!trip)return null;
 const packageTrips=trips.length?trips:[trip];
 const tripAmount=packageTrips.reduce((sum,item)=>sum+Number(item.price_per_person),0)*passengerCount;
 const discountAmount=packageTrips.length>3?Math.floor(tripAmount*0.2):0;
 const pickupTotal=form.vehicle_required?Number(form.vehicle_rate_per_person)*passengerCount*(form.return_trip?2:1):0;
 const total=tripAmount-discountAmount+pickupTotal;
 const today=new Date().toISOString().slice(0,10);
 function submit(event){
  event.preventDefault();
  if(form.vehicle_required&&passengerCount>15){setError('Vehicle options are available for groups up to 15 passengers.');return}
  setError('');
  onSubmit(event);
 }
 return <div className="modalback" onClick={onClose}><div className="modal winter-modal" onClick={event=>event.stopPropagation()}>
  <button className="close" onClick={onClose} aria-label="Close trip booking"><X/></button>
  {!booking?<><span className="eyebrow">{packageTrips.length>1?'MULTI-STOP PACKAGE':trip.category.replace('_',' ')}</span><h2>{packageTrips.length>1?`${packageTrips.length} stops in ${trip.district}`:trip.name}</h2><p className="muted">{packageTrips.map(item=>item.name).join(' · ')}</p>
   <form onSubmit={submit} className="bookingform">
    <div className="twocol"><label>Full name<input required minLength="2" maxLength="160" value={form.customer_name} onChange={event=>setForm({...form,customer_name:event.target.value})}/></label><label>Phone (add country code for WhatsApp)<input required type="tel" minLength="8" maxLength="30" value={form.phone} onChange={event=>setForm({...form,phone:event.target.value})}/></label></div>
    <label>Email address<input required type="email" value={form.email} onChange={event=>setForm({...form,email:event.target.value})}/></label>
    <WhatsAppFields form={form} setForm={setForm} emailNotificationsEnabled={config.email_notifications_enabled} whatsappNotificationsEnabled={config.whatsapp_notifications_enabled}/>
    <div className="twocol"><label>Travel date<input required type="date" min={today} value={form.travel_date} onChange={event=>setForm({...form,travel_date:event.target.value})}/></label><label>Adults<input type="number" min="1" max="30" value={form.adults} onChange={event=>onPassengerCountChange('adults',event.target.value)}/></label></div>
    <label>Children<input type="number" min="0" max="30" value={form.children} onChange={event=>onPassengerCountChange('children',event.target.value)}/></label>
    <AccommodationFields form={form} setForm={setForm} district={trip.district}/>
    <label>Vehicle required?<select value={form.vehicle_required?'yes':'no'} onChange={event=>{
     const required=event.target.value==='yes';
     const vehicle=vehicles.find(item=>item.capacity>=passengerCount);
     setForm({...form,vehicle_required:required,vehicle_arrangement:required?'company':'none',vehicle_type:required&&vehicle?vehicle.type:'none',vehicle_model:required&&vehicle?vehicle.models[0]:'',vehicle_rate_per_person:required&&vehicle?vehicle.rate:0,return_trip:false});
    }}><option value="no">No</option><option value="yes">Yes</option></select></label>
    {form.vehicle_required?<><div className="twocol"><label>Vehicle arrangement<select value={form.vehicle_arrangement} onChange={event=>{
     const arrangement=event.target.value;
     const vehicle=vehicles.find(item=>item.type===form.vehicle_type);
     setForm({...form,vehicle_arrangement:arrangement,vehicle_rate_per_person:arrangement==='company'&&vehicle?vehicle.rate:0});
    }}><option value="company">Company arranged</option><option value="self_arranged">I'll self-arrange</option></select></label><label>Pickup location<select value={form.pickup_location} onChange={event=>setForm({...form,pickup_location:event.target.value})}><option>Delhi/NCR</option><option>Gurugram</option></select></label></div>
     <div className="twocol"><label>Preferred vehicle<select value={`${form.vehicle_type}|${form.vehicle_model}`} onChange={event=>{
      const [type,model]=event.target.value.split('|');
      const vehicle=vehicles.find(item=>item.type===type);
      setForm({...form,vehicle_type:type,vehicle_model:model,vehicle_rate_per_person:form.vehicle_arrangement==='company'?vehicle.rate:0});
     }}>{availableVehicles.map(vehicle=><optgroup key={vehicle.type} label={`${vehicle.type.replace('_',' ')} · max ${vehicle.capacity} passengers`}>{vehicle.models.map(model=><option key={model} value={`${vehicle.type}|${model}`}>{model} · {form.vehicle_arrangement==='company'?money(vehicle.rate)+' / person':'self-arranged'}</option>)}</optgroup>)}</select></label><label>Journey<select value={form.return_trip?'return':'one_way'} onChange={event=>setForm({...form,return_trip:event.target.value==='return'})}><option value="one_way">One way</option><option value="return">Return (double transport charge)</option></select></label></div>
    </>:<p className="muted">No vehicle required.</p>}
    <label>Special requirements<textarea maxLength="3000" value={form.requirements} onChange={event=>setForm({...form,requirements:event.target.value})}/></label>
    {error&&<p className="winter-error" role="alert">{error}</p>}
    <div className="pricebox">{packageTrips.map(item=><React.Fragment key={item.id}><span>{item.name} ({money(item.price_per_person)} × {passengerCount})</span><b>{money(Number(item.price_per_person)*passengerCount)}</b></React.Fragment>)}<span>Package subtotal</span><b>{money(tripAmount)}</b>{discountAmount>0&&<><span>Multi-stop discount (20%)</span><b>−{money(discountAmount)}</b></>}{form.vehicle_required&&<><span>Pickup and vehicle</span><b>{money(pickupTotal)}</b></>}<span>Estimated total</span><b>{money(total)}</b></div>
    <button className="primary full">Create booking request <ArrowRight size={16}/></button>
   </form>
  </>:<div className="paymentbox"><div className="successicon"><ShieldCheck/></div><h2>Booking request created</h2><p>Reference: <b>{booking.reference}</b></p><p className="muted">{form.customer_name} · {form.email} · {form.phone}</p><p className="muted">{(booking.destinations||packageTrips.map(item=>item.name)).join(' · ')} · {form.travel_date}</p><AccommodationLinks district={trip.district} stayType={form.stay_type} requirements={form.stay_requirements}/>
   <div className="pricebox"><span>Package subtotal</span><b>{money(booking.trip_amount)}</b>{booking.discount_amount>0&&<><span>Multi-stop discount (20%)</span><b>−{money(booking.discount_amount)}</b></>}{booking.vehicle_required&&<><span>Pickup total</span><b>{money(booking.pickup_total)}</b></>}<span>Total estimate</span><b>{money(booking.total_amount)}</b><span>Advance ({booking.advance_percent}%)</span><b>{money(booking.advance_amount)}</b><span>Balance payable later</span><b>{money(booking.balance_amount)}</b></div>
   <UpiPaymentPanel booking={booking} email={form.email}/>
  </div>}
 </div></div>
}

export default function App(){
 const [winterOffers,setWinterOffers]=useState([]),[winterOffer,setWinterOffer]=useState(null);
 const [homestayDestination,setHomestayDestination]=useState(null);
 const [items,setItems]=useState([]),[category,setCategory]=useState('all'),[division,setDivision]=useState('all'),[area,setArea]=useState('all'),[subarea,setSubarea]=useState('all'),[query,setQuery]=useState(''),[selected,setSelected]=useState(null),[selectedTrips,setSelectedTrips]=useState([]),[packageStops,setPackageStops]=useState([]),[booking,setBooking]=useState(null),[notice,setNotice]=useState(''),[admin,setAdmin]=useState(window.location.pathname==='/dashboard'),[token,setToken]=useState(''),[rows,setRows]=useState([]),[destinations,setDestinations]=useState([]),[summary,setSummary]=useState(null),[login,setLogin]=useState({username:'',password:''}),[ticket,setTicket]=useState({name:'',email:'',phone:'',message:''}),[cfg,setCfg]=useState({});
 const [form,setForm]=useState({customer_name:'',email:'',phone:'',whatsapp_number:'',whatsapp_same_as_phone:true,whatsapp_updates:false,travel_date:'',adults:2,children:0,stay_type:'either',stay_requirements:'',hotel_preference:'',requirements:'',vehicle_required:true,vehicle_arrangement:'company',pickup_location:'Delhi/NCR',vehicle_type:'5_seater',vehicle_model:'Maruti Dzire',vehicle_rate_per_person:900,return_trip:false});
 async function refresh(){try{const [d,c,w]=await Promise.all([fetch(API+'/api/destinations').then(r=>r.json()),fetch(API+'/api/config').then(r=>r.json()),fetch(API+'/api/winter-treks').then(r=>r.json())]);setItems(Array.isArray(d)?d:[]);setCfg(c);setWinterOffers(Array.isArray(w)?w:[])}catch{setNotice('Could not connect to the API. Start the backend and refresh.')}}
 useEffect(()=>{refresh()},[]);
 useEffect(()=>{
  const syncRoute=()=>{
   const path=window.location.pathname;
   setAdmin(path==='/dashboard');
   const slug=path.startsWith('/winter-treks/')?path.slice('/winter-treks/'.length).split('/')[0]:'';
    const staySlug=path.startsWith('/homestays/')?path.slice('/homestays/'.length).split('/')[0]:'';
   if(slug&&!winterOffers.length)return;
   const offer=winterOffers.find(item=>item.slug===slug)||null;
    const stay=HOMESTAY_DESTINATIONS.find(item=>item.slug===staySlug)||null;
   if(slug&&!offer)window.history.replaceState({},'','/');
    if(staySlug&&!stay)window.history.replaceState({},'','/');
   setWinterOffer(offer);
    setHomestayDestination(stay);
   setBooking(null);
  };
  window.addEventListener('popstate',syncRoute);
  syncRoute();
  return()=>window.removeEventListener('popstate',syncRoute);
 },[winterOffers]);
 function navigateDashboard(show){const path=show?'/dashboard':'/';if(window.location.pathname!==path)window.history.pushState({},'',path);setAdmin(show);setNotice('');setHomestayDestination(null);if(show){setWinterOffer(null);setBooking(null)}}
 function openWinterOffer(offer){const path=offer.detail_url||`/winter-treks/${offer.slug}`;if(window.location.pathname!==path)window.history.pushState({},'',path);setAdmin(false);setWinterOffer(offer);setHomestayDestination(null);setBooking(null);setSelected(null)}
 function closeWinterOffer(){if(window.location.pathname.startsWith('/winter-treks/'))window.history.pushState({},'','/');setWinterOffer(null);setBooking(null)}
 function openHomestayDestination(destination){const path=`/homestays/${destination.slug}`;if(window.location.pathname!==path)window.history.pushState({},'',path);setAdmin(false);setWinterOffer(null);setHomestayDestination(destination);setBooking(null);setSelected(null)}
 function closeHomestayDetails(){window.history.pushState({},'','/#homestays');setHomestayDestination(null)}
 useEffect(()=>{if(winterOffer&&notice.startsWith('Payment verified!'))closeWinterOffer()},[winterOffer,notice]);
 const categoryItems=items.filter(x=>category==='all'||x.category===category);
 const divisions=[...new Set(categoryItems.map(x=>x.division).filter(Boolean))].sort();
 const selectedDivision=divisions.includes(division)?division:'all';
 const areas=[...new Set(categoryItems.filter(x=>selectedDivision==='all'||x.division===selectedDivision).map(x=>x.district).filter(Boolean))].sort();
 const selectedArea=areas.includes(area)?area:'all';
 const subareas=[...new Set(categoryItems.filter(x=>selectedArea==='all'||x.district===selectedArea).map(x=>x.subarea||x.name))].sort();
 const selectedSubarea=subareas.includes(subarea)?subarea:'all';
 const filtered=categoryItems.filter(x=>(selectedDivision==='all'||x.division===selectedDivision)&&(selectedArea==='all'||x.district===selectedArea)&&(selectedSubarea==='all'||(x.subarea||x.name)===selectedSubarea)&&x.name.toLowerCase().includes(query.toLowerCase()));
 const passengerCount=Number(form.adults)+Number(form.children);
 const availableVehicles=vehicles.filter(vehicle=>vehicle.capacity>=passengerCount);
 function updatePassengerCount(field,value){setForm(current=>{const next={...current,[field]:Number(value)};const count=next.adults+next.children;const allowed=vehicles.find(vehicle=>vehicle.capacity>=count);const selectedVehicle=vehicles.find(vehicle=>vehicle.type===next.vehicle_type);if(next.vehicle_required&&allowed&&(!selectedVehicle||selectedVehicle.capacity<count)){next.vehicle_type=allowed.type;next.vehicle_model=allowed.models[0];next.vehicle_rate_per_person=next.vehicle_arrangement==='company'?allowed.rate:0}return next})}
 function togglePackageStop(item){if(packageStops.some(stop=>stop.id===item.id)){setPackageStops(packageStops.filter(stop=>stop.id!==item.id));return}if(packageStops.length>=10){setNotice('A package can include up to 10 locations.');return}if(packageStops.length&&packageStops[0].district!==item.district){setNotice('Multi-stop packages must stay within one district. Remove the current stops to start another district.');return}setPackageStops([...packageStops,item])}
 function openPackageBooking(){if(!packageStops.length)return;setSelected(packageStops[0]);setSelectedTrips(packageStops);setBooking(null)}
 async function startBooking(e){e.preventDefault();if(form.vehicle_required&&passengerCount>15){setNotice('Vehicle options are available for groups of up to 15 passengers.');return}try{const chosen=selectedTrips.length?selectedTrips:[selected];const r=await fetch(API+'/api/bookings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...form,whatsapp_number:form.whatsapp_same_as_phone?form.phone:form.whatsapp_number,destination_id:chosen[0].id,destination_ids:chosen.map(item=>item.id)})});const data=await r.json();if(!r.ok)throw Error(formatApiError(data.detail,'Booking failed'));setBooking(data);setNotice('Booking created: '+data.reference)}catch(e){setNotice(errorMessage(e,'Booking failed'))}}
 async function startWinterBooking(formData){if(formData.vehicle_required&&Number(formData.adults)+Number(formData.children)>15){setNotice('Vehicle options are available for groups of up to 15 passengers.');return}try{const r=await fetch(API+'/api/bookings',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({...formData,whatsapp_number:formData.whatsapp_same_as_phone?formData.phone:formData.whatsapp_number,destination_id:winterOffer.destination_id,winter_trek_offer_id:winterOffer.id})});const data=await r.json();if(!r.ok)throw Error(formatApiError(data.detail,'Winter booking failed'));setBooking(data);setNotice('Winter booking created: '+data.reference)}catch(e){setNotice(errorMessage(e,'Winter booking failed'))}}
 async function adminLogin(e){e.preventDefault();const r=await fetch(API+'/api/auth/login',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(login)});const d=await r.json();if(!r.ok){setNotice(d.detail||'Login failed');return}setToken(d.access_token);navigateDashboard(true);loadAdmin(d.access_token)}
 async function loadAdmin(t=token){const h={Authorization:'Bearer '+t};try{const responses=await Promise.all([fetch(API+'/api/admin/summary',{headers:h}),fetch(API+'/api/admin/bookings',{headers:h}),fetch(API+'/api/admin/destinations',{headers:h})]);const data=await Promise.all(responses.map(async r=>{const value=await r.json();if(!r.ok)throw Error(value.detail||'Could not load dashboard records');return value}));setSummary(data[0]);setRows(data[1]);setDestinations(data[2])}catch(e){setNotice(e.message)}}
 async function verifyUpiPayment(ref){try{const response=await fetch(API+'/api/admin/bookings/'+ref+'/verify-upi',{method:'POST',headers:{Authorization:'Bearer '+token}});const result=await response.json();if(!response.ok)throw Error(result.detail||'Could not verify UPI payment');setNotice('Verified '+ref+': received '+money(result.paid_amount)+', due '+money(result.balance_amount));await loadAdmin()}catch(e){setNotice(e.message)}}
 async function updateStatus(ref,status){await fetch(API+'/api/admin/bookings/'+ref,{method:'PATCH',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({booking_status:status})});loadAdmin()}
 async function sendTicket(e){e.preventDefault();const r=await fetch(API+'/api/support',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(ticket)});const d=await r.json();setNotice(r.ok?'Support request received. Ticket #'+d.ticket_id:d.detail||'Could not submit ticket');}
 const img=(x)=>x.image_url||({trekking:'https://images.unsplash.com/photo-1464822759023-fed622ff2c3b?w=900',boating:'https://images.unsplash.com/photo-1500375592092-40eb2168fd21?w=900'}[x.category]||'https://images.unsplash.com/photo-1470770841072-f978cf4d019e?w=900');
 return <><header><a className="brand" href={admin||winterOffer||homestayDestination?'/':'#'} onClick={admin?e=>{e.preventDefault();navigateDashboard(false)}:undefined}><span className="brandmark"><Mountain/></span><span>EXPLORE <b>UTTARAKHAND</b><small>DISCOVER THE HIMALAYAS</small></span></a><nav><a href={admin||winterOffer||homestayDestination?'/#experiences':'#experiences'}>Experiences</a><a href={admin||winterOffer||homestayDestination?'/#homestays':'#homestays'}>Homestays</a><a href={admin||winterOffer||homestayDestination?'/#why':'#why'}>Why us</a><a href={admin||winterOffer||homestayDestination?'/#support':'#support'}>Contact</a><button className="adminlink" onClick={()=>navigateDashboard(!admin)}>{admin?'Home':'Admin dashboard'}</button></nav><a className="call" href={'tel:'+(cfg.support_phone||'+918077490417')}><Phone size={16}/> Talk to us</a></header>
 {notice&&<div className="notice">{notice}<button onClick={()=>setNotice('')}><X size={16}/></button></div>}
 {admin?(
  <main className="adminpage">
   <div className="sectionhead"><span className="eyebrow">OPERATIONS</span><h1>Admin dashboard</h1><p>Manage bookings and customer enquiries.</p></div>
   {!token?<form className="login panel" onSubmit={adminLogin}><h2>Administrator login</h2><input type="text" autoComplete="username" placeholder="Admin name" required value={login.username} onChange={e=>setLogin({...login,username:e.target.value})}/><input type="password" autoComplete="current-password" placeholder="Password" required value={login.password} onChange={e=>setLogin({...login,password:e.target.value})}/><button className="primary">Sign in</button></form>:<>
    <div className="stats">{[['Bookings',summary?.bookings],['Bookings with payments',summary?.paid_bookings],['Payments received',money(summary?.revenue)],['Open support tickets',summary?.open_tickets]].map(([k,v])=><div key={k} className="stat panel"><small>{k}</small><strong>{v??'—'}</strong></div>)}</div>
    <div className="panel tablewrap"><div className="tabletitle"><h2>Recent bookings</h2><button className="secondary" onClick={()=>loadAdmin()}>Refresh</button></div><table><thead><tr><th>Reference / customer</th><th>Trip / date</th><th>Pickup / vehicle preference</th><th>Members</th><th>Amount</th><th>Payment</th><th>Booking status</th></tr></thead><tbody>{rows.map(b=><tr key={b.reference}><td><b>{b.reference}</b><br/>{b.customer_name}<br/><small>{b.email} · {b.phone}</small>{b.whatsapp_updates&&<><br/><small>WhatsApp updates: {b.whatsapp_number}</small></>}<p className="req">{b.requirements}</p></td><td>{b.winter_trek_name||((b.destinations||[b.destination]).join(' · '))}{b.winter_season&&<><br/><small>Winter {b.winter_season}</small></>}<br/>{b.travel_date}</td><td>{b.vehicle_required?<>{b.pickup_location}<br/>{b.vehicle_arrangement==='self_arranged'?'Self-arranged':'Company vehicle'} · {b.vehicle_type.replace('_',' ')}<br/><b>{b.vehicle_model}</b><br/><small>{money(b.vehicle_rate_per_person)} / person · pickup {money(b.pickup_total)}{b.return_trip?' · Return trip':''}</small></>:'No'}</td><td>{b.members}</td><td>Trip {money(b.trip_amount)}{b.discount_amount>0&&<><br/>Discount −{money(b.discount_amount)}</>}{b.gst_amount>0&&<> <br/>GST {money(b.gst_amount)}</>}<br/>Total {money(b.total_amount)}<br/><small>Paid {money(b.paid_amount)} · Advance {money(b.advance_amount)} · Due {money(b.balance_amount)}</small></td><td>{b.payment_status}{b.upi_payment_type&&<><br/><small>{b.upi_payment_type==='full'?'Full payment':'Advance'} · expected {money(b.upi_payment_amount)}<br/>{b.upi_payment_reference}</small></>}{b.upi_transaction_reference&&<><br/><small>UTR: {b.upi_transaction_reference}</small></>}{b.payment_status==='verification_pending'&&<><br/><button className="secondary" onClick={()=>verifyUpiPayment(b.reference)}>Verify UPI</button></>}</td><td><select value={b.booking_status} onChange={e=>updateStatus(b.reference,e.target.value)}><option>awaiting_payment</option><option>confirmed</option><option>cancelled</option><option>completed</option></select></td></tr>)}</tbody></table></div>
   </>}
  </main>
 ):homestayDestination?<HomestayDetails destination={homestayDestination} onBack={closeHomestayDetails}/>:<><section className="hero"><div className="heroimage"></div><div className="hero-content"><span className="eyebrow light">YOUR MOUNTAIN STORY STARTS HERE</span><h1>Find your<br/><em>own kind</em> of<br/>mountain magic.</h1><p>From high-altitude trails to quiet lakeside escapes, discover Uttarakhand your way.</p><a className="primary" href="#experiences">Explore experiences <ArrowRight size={17}/></a><div className="hero-note"><ShieldCheck size={17}/> Thoughtful trips · Local experiences · Real people</div></div><div className="hero-tag"><Compass/> {items.length}+ curated starter experiences</div></section>
 <section className="intro" id="why"><span className="eyebrow">THE HIMALAYAS, YOUR WAY</span><h2>Big adventures.<br/><em>Beautifully personal.</em></h2><p>Choose a trek, a slow family holiday, a boat ride or a getaway with friends. Tell us what you need and we'll help shape the journey.</p><div className="features"><div><Mountain/><b>Trail to summit</b><small>Guided trekking experiences</small></div><div><Waves/><b>Lake days</b><small>Boating and lakeside escapes</small></div><div><Users/><b>Together trips</b><small>Family and friends packages</small></div><div><Hotel/><b>Stay your way</b><small>Hotels, homestays and camps</small></div></div></section>
 {winterOffers.length>0&&<WinterTreksSection offers={winterOffers} onSelect={openWinterOffer}/>}
 <HomestaysSection onSelect={openHomestayDestination}/>
 <section className="experiences" id="experiences">
  <div className="sectionhead"><span className="eyebrow">FIND YOUR EXPERIENCE</span><h2>Where will the road take you?</h2><p>Selected comparable treks are priced ₹500 below market reference rates. Other trips retain their listed rate. Confirm inclusions, taxes and current trail conditions before booking.</p></div>
  <div className="filters"><div className="tabs">{categories.map(([v,l])=><button key={v} className={category===v?'active':''} onClick={()=>{setCategory(v);setArea('all');setSubarea('all')}}>{l}</button>)}</div><div className="filtercontrols"><label className="locationfilter">Division<select aria-label="Filter by division" value={selectedDivision} onChange={e=>{setDivision(e.target.value);setArea('all');setSubarea('all')}}><option value="all">All divisions</option>{divisions.map(x=><option key={x} value={x}>{x}</option>)}</select></label><label className="locationfilter">Area / district<select aria-label="Filter by area or district" value={selectedArea} onChange={e=>{setArea(e.target.value);setSubarea('all')}}><option value="all">All areas</option>{areas.map(x=><option key={x} value={x}>{x}</option>)}</select></label><label className="locationfilter">Sub-area / location<select aria-label="Filter by sub-area or location" value={selectedSubarea} onChange={e=>setSubarea(e.target.value)}><option value="all">All locations</option>{subareas.map(x=><option key={x} value={x}>{x}</option>)}</select></label></div><label className="search"><Search size={17}/><input value={query} onChange={e=>setQuery(e.target.value)} placeholder="Search a destination"/></label></div>
  <div className="cards">{filtered.map(x=><article key={x.id} className="tripcard"><div className="tripimg" style={{backgroundImage:`url("${img(x)}")`}}><span>{x.category.replace('_',' ')}</span>{x.image_credit&&<div className="image-credit" aria-label={`Photo credit and license for ${x.name}`}><a href={x.image_source_url} target="_blank" rel="noopener noreferrer">Photo: {x.image_credit}</a>{x.image_license&&<a href={x.image_license_url||x.image_source_url} target="_blank" rel="noopener noreferrer">{x.image_license}</a>}</div>}</div><div className="tripbody"><div className="location"><MapPin size={14}/>{x.division} · {x.district}</div><h3>{x.name}</h3><p>{x.description}</p>{x.reference_url&&<a className="registration-inline" href={x.reference_url} target="_blank" rel="noopener noreferrer">Reserve information <ArrowRight size={13}/></a>}<div className="tripmeta"><span><CalendarDays size={14}/>{x.duration_days} days</span><span>{x.difficulty}</span></div><div className="tripfoot"><div>{x.market_price_per_person?<><small>Market reference</small><s className="oldprice">{money(x.market_price_per_person)}</s><b>{money(x.price_per_person)} <small>/ person</small></b><small>Save {money(x.market_price_per_person-x.price_per_person)} per person</small></>:<><small>Starting from</small><b>{money(x.price_per_person)} <small>/ person</small></b></>}</div><button onClick={()=>{setSelected(x);setSelectedTrips([x]);setBooking(null)}}>Plan this trip <ArrowRight size={16}/></button></div><button className="package-toggle" type="button" aria-pressed={packageStops.some(stop=>stop.id===x.id)} onClick={()=>togglePackageStop(x)}>{packageStops.some(stop=>stop.id===x.id)?'Remove from package':'Add to same-district package'} <ArrowRight size={14}/></button></div></article>)}</div>{filtered.length===0&&<div className="empty">No matching verified experiences yet. Contact us for a custom trip.</div>}
  {packageStops.length>0&&<div className="package-builder"><div><span className="eyebrow">CUSTOM {packageStops[0].division.toUpperCase()} PACKAGE</span><h3>{packageStops.length} selected stop{packageStops.length===1?'':'s'} in {packageStops[0].district}</h3><div className="package-stop-list">{packageStops.map(stop=><button key={stop.id} type="button" aria-label={`Remove ${stop.name} from package`} onClick={()=>togglePackageStop(stop)}>{stop.name} <X size={12}/></button>)}</div><small>{packageStops.length>3?'20% package discount applied to trip subtotal.':'Add '+(4-packageStops.length)+' more location'+(packageStops.length===3?'':'s')+' for 20% off the trip subtotal.'}</small></div><button className="primary" onClick={openPackageBooking}>Plan this route <ArrowRight size={16}/></button></div>}
 </section>
 <section className="registration-cta"><div><span className="eyebrow light">OFFICIAL PILGRIM REGISTRATION</span><h2>Char Dham &amp; Hemkund Sahib Yatra</h2><p>Use Uttarakhand Tourism's Tourist Care portal for official registration. Check current registration requirements, temple opening dates and travel advisories directly with the government.</p></div><a className="primary" href={OFFICIAL_YATRA_REGISTRATION_URL} target="_blank" rel="noopener noreferrer">Open registration portal <ArrowRight size={16}/></a></section>
 <section className="group"><div><span className="eyebrow light">MADE FOR YOUR PEOPLE</span><h2>Family memories.<br/><em>Friendship stories.</em></h2><p>Tell us your group size, preferred stay and travel dates. Our team can help customize a trip around your pace and budget.</p><a href="#support" className="outline">Plan a group trip <ArrowRight size={16}/></a></div><div className="groupimage"></div></section>
 <section className="support" id="support"><div className="sectionhead"><span className="eyebrow">HERE WHEN YOU NEED US</span><h2>Let's plan something<br/><em>worth remembering.</em></h2><p>Questions, special requests or a little help choosing? Reach our team.</p></div><div className="supportgrid"><div className="contactcards"><a href={'https://wa.me/'+(cfg.support_whatsapp||'918077490417')}><MessageCircle/><span><b>WhatsApp</b><small>Chat with our team</small></span><ArrowRight/></a><a href={'tel:'+(cfg.support_phone||'+918077490417')}><Phone/><span><b>Call us</b><small>{cfg.support_phone||'+91 80774 90417'}</small></span><ArrowRight/></a><a href={'mailto:'+(cfg.support_email||'hello@example.com')}><Mail/><span><b>Email</b><small>{cfg.support_email||'hello@example.com'}</small></span><ArrowRight/></a></div><form className="panel ticketform" onSubmit={sendTicket}><h3>Send us a message</h3><input required placeholder="Your name" value={ticket.name} onChange={e=>setTicket({...ticket,name:e.target.value})}/><input required type="email" placeholder="Email address" value={ticket.email} onChange={e=>setTicket({...ticket,email:e.target.value})}/><input placeholder="Phone number" value={ticket.phone} onChange={e=>setTicket({...ticket,phone:e.target.value})}/><textarea required placeholder="How can we help?" value={ticket.message} onChange={e=>setTicket({...ticket,message:e.target.value})}/><button className="primary">Submit enquiry <ArrowRight size={16}/></button></form></div></section>
 <footer><a className="brand" href="#"><span className="brandmark"><Mountain/></span><span>EXPLORE <b>UTTARAKHAND</b><small>DISCOVER THE HIMALAYAS</small></span></a><span>© {new Date().getFullYear()} Explore Uttarakhand. Travel thoughtfully.</span><a href="#support">Get in touch ↗</a><a href="https://www.instagram.com/kalkipande?dmpr=MW41cXczNHh5ajJtYg==" target="_blank" rel="noopener noreferrer">Kalki Pande on Instagram ↗</a></footer></>}
 {admin&&token&&<TripRecords trips={destinations.filter(trip=>trip.active&&trip.verified)}/>}
  <TripBookingModal trip={selected} trips={selectedTrips} booking={booking} form={form} setForm={setForm} onClose={()=>{setSelected(null);setBooking(null)}} onSubmit={startBooking} passengerCount={passengerCount} availableVehicles={availableVehicles} onPassengerCountChange={updatePassengerCount} config={cfg}/>
  <WinterBookingModal offer={winterOffer} booking={booking} onClose={closeWinterOffer} onSubmit={startWinterBooking} config={cfg}/>
 </>
}
