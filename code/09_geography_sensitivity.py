"""Check individually supported associations without an all-X joint model."""
from geo_common import *
import importlib.util
from scipy.stats import t,f

def family_terms(xx):
 k=xx.term;layer=xx.layer
 if xx.kind=='categorical':return ['shape_street_network','shape_node_cluster']
 if xx.family=='设施功能':return ['log_density','diversity','commercial_share','tourism_share']
 if xx.family=='地表景观':return ['impervious_share','water_share','vegetation_water_share']
 if xx.family=='路网':return ['log_junction_density','pedestrian_length_share']
 if xx.family=='建筑':return list(dict.fromkeys(['building_coverage','log_median_building_area','median_compactness','orientation_coherence4','log_area_heterogeneity',k]))
 if xx.family=='地形':return list(dict.fromkeys([k,'mean_elevation_m' if k!='mean_elevation_m' else 'elevation_relief_m']))
 if xx.family in ['居住人口','夜间背景','品牌供给']:return [k,'log_density']
 pref='city_' if layer==LAYERS[1] else 'prov_'
 if k.endswith('primary_share'):return [k,pref+'tertiary_share']
 if xx.family=='产业结构':return [pref+'secondary_share',pref+'tertiary_share']
 if k.endswith('log_gdp_total'):return [k,pref+'urban_share']
 if k.endswith('urban_share'):return [k,pref+'log_gdp_pc',pref+'log_population']
 if k.endswith('log_income_pc'):return [k,pref+'log_population']
 return [pref+'log_gdp_pc',pref+'log_population']

def wild_studentized(q,terms,rr,seed):
 z=fit(q,terms,rr);x=z['x'];y=q[rr.outcome].to_numpy();c=control_matrix(q,rr);cp=np.linalg.pinv(c);e=y-c@(cp@y);h=np.sum(c*cp.T,axis=1);e=e/np.sqrt(np.maximum(1-h,1e-6));a=np.linalg.inv(x.T@x)@x.T;ii=[z['names'].index(k) for k in terms];group,codes=np.unique(q.province,return_inverse=True);g=len(group);n,k=x.shape;factor=g/(g-1)*(n-1)/(n-k);ls=[np.array([np.where(codes==j,a[i],0) for j in range(g)]) for i in ii];bb=z['beta'][ii];vv=z['cov'][np.ix_(ii,ii)];obs=float(bb@np.linalg.solve(vv,bb)/len(ii));rng=np.random.default_rng(seed);count=0;valid=0
 for start in range(0,9999,250):
  num=min(250,9999-start);w=rng.choice([-1.,1.],size=(g,num));star=e[:,None]*w[codes];beta=a@star;res=star-x@beta;scores=[l@res for l in ls]
  if len(ii)==1:
   variance=factor*np.sum(scores[0]**2,axis=0);ok=variance>1e-20;stat=beta[ii[0]]**2/np.maximum(variance,1e-20)
  else:
   v1=factor*np.sum(scores[0]**2,axis=0);v2=factor*np.sum(scores[1]**2,axis=0);v12=factor*np.sum(scores[0]*scores[1],axis=0);det=v1*v2-v12*v12;ok=det>1e-25;b1,b2=beta[ii];stat=(b1*b1*v2+b2*b2*v1-2*b1*b2*v12)/np.maximum(2*det,1e-25)
  count+=int(((stat>=obs-1e-12)&ok).sum());valid+=int(ok.sum())
 raw=q[terms].to_numpy();resx=raw-c@(cp@raw);mass=np.sum(resx*resx,axis=1);shares=np.array([mass[codes==j].sum() for j in range(g)]);shares=shares/shares.sum();effective=1/np.sum(shares**2)
 return dict(p_wild_studentized=(count+1)/(valid+1),wild_valid_draws=valid,partial_leverage_effective_provinces=float(effective),max_partial_leverage=float(shares.max()),max_leverage_province=group[int(np.argmax(shares))])

def main():
 sp=importlib.util.spec_from_file_location('single',Path(__file__).resolve().with_name('08_geography_single_indicator.py'));single=importlib.util.module_from_spec(sp);sp.loader.exec_module(single);x=read('X_408.csv');y=read('Y_204.csv');ys=read('Y_source_unique_204.csv');d=x[x.radius_m.eq(500)].merge(y,on='block_id',validate='one_to_one');d1=x[x.radius_m.eq(1000)].merge(y,on='block_id',validate='one_to_one');du=x[x.radius_m.eq(500)].merge(ys,on='block_id',validate='one_to_one');reg=read('geography_outcomes.csv',keep_default_na=False).set_index('outcome',drop=False);xr=read('geography_indicators.csv',keep_default_na=False).set_index('term',drop=False);allrows=read_result('single_indicator_all.csv');selected=allrows[allrows.panel.eq('own_available')&allrows.q_global.lt(.05)].copy();protocol=read_json('scale_protocol.json');rows=[];boots=[];skips=[];unresolved=set(d.loc[d['center_unresolved'].astype(str).str.lower().eq('true'),'block_id'])
 def estimate(q,rr,xx,terms,spec,reference,fe=False,w=False):
  tag=dict(outcome=rr.outcome,term=xx.term,specification=spec,layer=xx.layer)
  try:
   q=q.dropna(subset=terms+[rr.outcome]+controls(rr)).copy();z=fit(q,terms,rr,fe=fe,weights=1/q.groupby('province').block_id.transform('size') if w else None);target=['shape_street_network','shape_node_cluster'] if xx.kind=='categorical' else [xx.term];ii=[z['names'].index(k) for k in target];b=z['beta'][ii];v=z['cov'][np.ix_(ii,ii)]
   if len(ii)==1:
    se=z['se'][ii[0]];p=float(2*t.sf(abs(b[0]/se),z['g']-1));rescale=reference.X_SD/q[xx.term].std(ddof=0);beta=b[0]*rescale;low=beta-z['cut']*se*rescale;high=beta+z['cut']*se*rescale
   else:p=float(f.sf(b@np.linalg.solve(v,b)/2,2,z['g']-1));beta=low=high=np.nan
   other=[i for i in range(z['x'].shape[1]) if i not in ii];targetmatrix=z['x'][:,ii];rest=z['x'][:,other];aux=np.linalg.lstsq(rest,targetmatrix,rcond=None)[0];vres=targetmatrix-rest@aux;vif=float(np.max(np.sum((targetmatrix-targetmatrix.mean(axis=0))**2,axis=0)/np.sum(vres**2,axis=0)))
   rows.append(tag|dict(n=z['n'],provinces=z['g'],effect=beta,low=low,high=high,p=p,VIF=vif,terms=json.dumps(terms,ensure_ascii=False)));return q
  except (ValueError,np.linalg.LinAlgError) as ex:skips.append(tag|dict(reason=str(ex)));return None
 for j,ref in enumerate(selected.itertuples()):
  rr=reg.loc[ref.outcome];xx=xr.loc[ref.term];q,targets=single.sample(d,rr,xx);boots.append(dict(outcome=ref.outcome,term=ref.term,**wild_studentized(q,targets,rr,SEED+j)))
  if xx.layer==LAYERS[0] and xx.kind=='numeric' and xx.term!='log_nightlight':estimate(d1,rr,xx,targets,'radius_1000',ref)
  uq=du
  if xx.kind=='categorical':uq=uq[uq.morphology.isin(['linear_path','street_network','node_cluster'])]
  estimate(uq,rr,xx,targets,'source_unique',ref);estimate(q,rr,xx,targets,'province_equal',ref,w=True)
  if xx.layer!=LAYERS[2]:estimate(q,rr,xx,targets,'province_fixed_effects',ref,fe=True)
  ft=family_terms(xx);fq=estimate(q,rr,xx,ft,'within_family',ref)
  if fq is not None:estimate(fq,rr,xx,targets,'within_family_same_sample_single',ref)
  cross=list(dict.fromkeys(targets+protocol['crossscale_controls'][xx.layer]));cq=estimate(q,rr,xx,cross,'small_crossscale_controls',ref)
  if cq is not None:estimate(cq,rr,xx,targets,'crossscale_same_sample_single',ref)
  estimate(q[~q.province.isin(['北京市','上海市','天津市','重庆市'])],rr,xx,targets,'exclude_municipalities',ref)
  quality=~q.block_id.isin(unresolved)
  if xx.family=='设施功能' or xx.term=='brand_share':quality&=~q.low_count
  if xx.family=='路网':quality&=~q.low_road_records
  if xx.family=='建筑':quality&=~q.road_alignment_suspect&(q.repaired_fraction.fillna(1)<=.05)&(q.overlap_fraction<=.05)
  estimate(q[quality],rr,xx,targets,'relevant_quality_exclusion',ref)
  for province in sorted(q.province.unique()):estimate(q[q.province.ne(province)],rr,xx,targets,'leaveout_'+province,ref)
  print('ASSOCIATION CHECK',j+1,len(selected),ref.term,ref.outcome,flush=True)
 r=pd.DataFrame(rows);save(r,'sensitivity_all_estimates.csv');save(pd.DataFrame(boots),'sensitivity_province_wild.csv');save(pd.DataFrame(skips),'sensitivity_unrun.csv');scored=[]
 for ref in selected.itertuples():
  rr=reg.loc[ref.outcome];xx=xr.loc[ref.term];z=r[r.outcome.eq(ref.outcome)&r.term.eq(ref.term)];b=next(a for a in boots if a['outcome']==ref.outcome and a['term']==ref.term)
  def passed(spec):
   a=z[z.specification.eq(spec)]
   if a.empty:return False
   a=a.iloc[0];return bool(a.p<.05 and (xx.kind=='categorical' or np.sign(a.effect)==np.sign(ref.effect)))
  ll=z[z.specification.str.startswith('leaveout_')];agreement=float((np.sign(ll.effect)==np.sign(ref.effect)).mean()) if xx.kind=='numeric' else float(ll.p.lt(.05).mean());requires_radius=xx.layer==LAYERS[0] and xx.kind=='numeric' and xx.term!='log_nightlight';cross=z[z.specification.eq('small_crossscale_controls')];vif=float(cross.VIF.iloc[0]) if len(cross) else np.nan;priority=passed('source_unique') and passed('within_family') and passed('small_crossscale_controls') and (not requires_radius or passed('radius_1000')) and agreement>=.9 and ref.province_RMSE_improvement>0 and b['p_wild_studentized']<.05 and np.isfinite(vif) and vif<=10 and b['partial_leverage_effective_provinces']>=10
  scored.append(ref._asdict()|dict(evidence_level='优先解释' if priority else '条件性关联',source_unique_pass=passed('source_unique'),within_family_pass=passed('within_family'),crossscale_pass=passed('small_crossscale_controls'),radius_check_required=requires_radius,radius_pass=passed('radius_1000') if requires_radius else None,leave_province_sign_agreement=agreement,crossscale_VIF=vif,**{k:v for k,v in b.items() if k not in ['outcome','term']}))
 s=pd.DataFrame(scored);save(s,'sensitivity_classification.csv');save(s[s.evidence_level.eq('优先解释')],'sensitivity_priority.csv');save_json(dict(primary_supported=len(s),priority=int(s.evidence_level.eq('优先解释').sum()),sensitivity_models=len(r),wild_bootstrap_checks=len(boots),wild_draws_each=9999,secondary_checks_not_new_independent_discoveries=True),'sensitivity_manifest.json');print('ASSOCIATION CHECKS COMPLETE',len(s),'supported;',int(s.evidence_level.eq('优先解释').sum()),'priority',flush=True)
if __name__=='__main__':main()
