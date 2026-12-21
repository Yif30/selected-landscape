"""Every X against every distinct Y: separate models, full tables before selection."""
from geo_common import *
from scipy.stats import t,f
from statsmodels.stats.multitest import multipletests

def prediction(c,z,y,province,ids):
 groups=np.unique(province);rows=[]
 for g in groups:
  test=province==g;train=~test;mu=z[train].mean(axis=0);sd=z[train].std(axis=0);sd=np.where(sd>1e-12,sd,1);zt=(z[train]-mu)/sd;ze=(z[test]-mu)/sd;xt=np.column_stack([c[train],zt]);xe=np.column_stack([c[test],ze]);base=c[test]@np.linalg.lstsq(c[train],y[train],rcond=None)[0];pred=xe@np.linalg.lstsq(xt,y[train],rcond=None)[0]
  rows.append(dict(held_out=g,test_n=int(test.sum()),training_n=int(train.sum()),MSE=float(np.mean((y[test]-pred)**2)),baseline_MSE=float(np.mean((y[test]-base)**2)),X_training_means=json.dumps(mu.tolist()),X_training_SDs=json.dumps(sd.tolist()),training_ids_sha256=hashlib.sha256('|'.join(ids[train]).encode()).hexdigest()))
 pe=np.mean([r['MSE'] for r in rows]);pb=np.mean([r['baseline_MSE'] for r in rows]);be=np.average([r['MSE'] for r in rows],weights=[r['test_n'] for r in rows]);bb=np.average([r['baseline_MSE'] for r in rows],weights=[r['test_n'] for r in rows]);return dict(prediction_R2_vs_control=1-pe/pb,province_RMSE_improvement=1-np.sqrt(pe/pb),block_RMSE_improvement=1-np.sqrt(be/bb)),rows

def sample(d,rr,xr):
 terms=[xr.term];q=d.dropna(subset=[rr.outcome]+controls(rr)).copy()
 if xr.kind=='categorical':
  q=q[q.morphology.isin(['linear_path','street_network','node_cluster'])];terms=['shape_street_network','shape_node_cluster']
  if not all(q[q.morphology.eq(k)].shape[0]>=20 and q[q.morphology.eq(k)].province.nunique()>=5 for k in ['linear_path','street_network','node_cluster']):raise ValueError('factor_category_requires20blocks5provinces')
 q=q.dropna(subset=terms)
 if len(q)<100 or q.province.nunique()<20:raise ValueError('requires100blocks20provinces')
 if q[rr.outcome].std(ddof=0)<1e-6:raise ValueError('no_outcome_variation')
 return q,terms

def main():
 x=read('X_204.csv');y=read('Y_204.csv');d=x.merge(y,on='block_id',validate='one_to_one');xr=read('geography_indicators.csv',keep_default_na=False);reg=read('geography_outcomes.csv',keep_default_na=False);reg=reg[reg.distinct_Y];protocol=read_json('scale_protocol.json');allcore=sum(protocol['core'].values(),[]);rows=[];contrasts=[];skips=[];preds=[]
 for rr in reg.itertuples():
  common=d.dropna(subset=allcore+[rr.outcome]+controls(rr))
  for xx in xr.itertuples():
   if xx.kind not in ['numeric','categorical']:continue
   for panel,frame in [('own_available',d),('same_core_sample',common)]:
    tag=dict(outcome=rr.outcome,Y_label=rr.label,domain=rr.domain,term=xx.term,X_label=xx.label,layer=xx.layer,family=xx.family,panel=panel,X_kind=xx.kind)
    try:
     q,terms=sample(frame,rr,xx);z=fit(q,terms,rr);n=z['n'];g=z['g'];c=control_matrix(q,rr);yy=q[rr.outcome].to_numpy();basepred=c@np.linalg.lstsq(c,yy,rcond=None)[0];sse0=np.sum((yy-basepred)**2);partial=max(0,(sse0-np.sum((yy-z['pred'])**2))/sse0);ySD=q[rr.outcome].std(ddof=0)
     if xx.kind=='numeric':
      ix=z['names'].index(xx.term);beta=z['beta'][ix];se=z['se'][ix];p=float(2*t.sf(abs(beta/se),g-1));effect=beta;lo=beta-z['cut']*se;hi=beta+z['cut']*se;pr=np.sign(beta)*np.sqrt(partial);bs=beta/ySD
     else:
      ii=[z['names'].index(k) for k in terms];b=z['beta'][ii];v=z['cov'][np.ix_(ii,ii)];p=float(f.sf(b@np.linalg.solve(v,b)/len(ii),len(ii),g-1));effect=lo=hi=se=bs=np.nan;pr=np.sqrt(partial)
      for i,k in enumerate(terms):
       ix=ii[i];sd=q[k].std(ddof=0);ef=z['beta'][ix]/sd;es=z['se'][ix]/sd;contrasts.append(tag|dict(contrast=k,n=n,provinces=g,effect=ef,low=ef-z['cut']*es,high=ef+z['cut']*es,p=float(2*t.sf(abs(ef/es),g-1))))
     cv,folds=prediction(c,q[terms].to_numpy(),yy,q.province.to_numpy(),q.block_id.to_numpy());preds.extend(tag|a for a in folds);rows.append(tag|dict(n=n,provinces=g,cities=q.city_id.nunique(),effect=effect,effect_se=se,low=lo,high=hi,standardized_beta=bs,standardized_low=lo/ySD,standardized_high=hi/ySD,Y_SD=ySD,partial_r=pr,partial_R2=partial,R2=z['R2'],adjusted_R2=z['adjusted_R2'],p=p,df=g-1,X_mean=float(q[terms[0]].mean()) if xx.kind=='numeric' else np.nan,X_SD=float(q[terms[0]].std(ddof=0)) if xx.kind=='numeric' else np.nan,**cv))
    except (ValueError,np.linalg.LinAlgError) as ex:skips.append(tag|dict(reason=str(ex)))
  print('ALL INDICATORS Y',rr.outcome,flush=True)
 r=pd.DataFrame(rows)
 for panel,ix in r.groupby('panel').groups.items():
  r.loc[ix,'q_global']=multipletests(r.loc[ix,'p'],method='fdr_bh')[1];r.loc[ix,'q_BY']=multipletests(r.loc[ix,'p'],method='fdr_by')[1]
  for k,ii in r.loc[ix].groupby('term').groups.items():r.loc[ii,'q_within_X']=multipletests(r.loc[ii,'p'],method='fdr_bh')[1]
  for k,ii in r.loc[ix].groupby('outcome').groups.items():r.loc[ii,'q_within_Y']=multipletests(r.loc[ii,'p'],method='fdr_bh')[1]
 save(r,'single_indicator_all.csv');save(pd.DataFrame(contrasts),'morphology_contrasts.csv');save(pd.DataFrame(skips),'single_indicator_unrun.csv');save(pd.DataFrame(preds),'single_indicator_provincial_predictions.csv.gz');primary=r[r.panel.eq('own_available')];save(primary[primary.q_global.lt(.05)],'single_indicator_global_supported.csv');save_json(dict(models=len(r),main_tests=len(primary),common_tests=int(r.panel.eq('same_core_sample').sum()),distinct_Ys_requested=len(reg),main_Ys_fitted=primary.outcome.nunique(),X_factors=primary.term.nunique(),main_FDR_supported=int(primary.q_global.lt(.05).sum()),skips=len(skips)),'single_indicator_manifest.json');print('EVERY INDICATOR REGRESSION COMPLETE',len(r),'models;',int(primary.q_global.lt(.05).sum()),'primary supported',flush=True)
if __name__=='__main__':main()
