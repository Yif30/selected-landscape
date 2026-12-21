"""Three parallel geographic vectors; matched samples and nested province CV."""
from geo_common import *
import sys
from statsmodels.stats.multitest import multipletests

LAMBDAS=np.array([0.,.1,1.,10.,100.,1000.])
def ridge_predict(trainX,testX,trainC,testC,trainY):
 # Ridge on geographic X only. Video controls and intercept remain unpenalized.
 mu=trainX.mean(axis=0);sd=trainX.std(axis=0);sd=np.where(sd>1e-12,sd,1.);z=(trainX-mu)/sd;zt=(testX-mu)/sd;cp=np.linalg.pinv(trainC);zr=z-trainC@(cp@z);yr=trainY-trainC@(cp@trainY);a=zr.T@zr;values,u=np.linalg.eigh(a);rhs=u.T@(zr.T@yr);den=values[:,None]+LAMBDAS[None,:];inv=np.divide(1.,den,out=np.zeros_like(den),where=den>1e-9);beta=u@(rhs[:,None]*inv);pred=(testC@(cp@trainY))[:,None]+(zt-testC@(cp@z))@beta
 return pred,mu,sd
def orthogonal(x):
 u,s,v=np.linalg.svd(x,full_matrices=False);rank=int(np.sum(s>s.max()*1e-10));return u[:,:rank]
def main():
 unique='--source-unique' in sys.argv;subdir='source_unique' if unique else None
 p=read_json('scale_protocol.json');core=p['core'];allcore=sum(core.values(),[]);x=read('X_204.csv');y=read('Y_source_unique_204.csv' if unique else 'Y_204.csv');d=x.merge(y,on='block_id',validate='one_to_one');reg=read('geography_outcomes.csv',keep_default_na=False);reg=reg[reg.distinct_Y];fits=[];folds=[];predictions=[];skips=[];samples=[]
 for yi,rr in enumerate(reg.itertuples()):
  q=d.dropna(subset=allcore+[rr.outcome]+controls(rr));g=q.province.nunique()
  if len(q)<100 or g<20 or q[rr.outcome].std(ddof=0)<1e-6:skips.append(dict(outcome=rr.outcome,n=len(q),provinces=g,reason='same_sample_requires100blocks20provinces'));continue
  yy=q[rr.outcome].to_numpy();c=control_matrix(q,rr);q0=orthogonal(c);e0=yy-q0@(q0.T@yy);base_sse=e0@e0;total=np.sum((yy-yy.mean())**2);base_r2=1-base_sse/total;groups,codes=np.unique(q.province,return_inverse=True);rng=np.random.default_rng(SEED+yi);wild=rng.choice([-1.,1.],size=(len(groups),9999));hc2=e0/np.sqrt(np.maximum(1-np.sum(q0*q0,axis=1),1e-6));samples.extend(dict(outcome=rr.outcome,block_id=b) for b in q.block_id)
  for layer,terms in core.items():
   a=q[terms].to_numpy();mu=a.mean(axis=0);sd=a.std(axis=0);sd=np.where(sd>1e-12,sd,1);design=np.column_stack([c,(a-mu)/sd]);qq=orthogonal(design);res=yy-qq@(qq.T@yy);sse=res@res;r2=1-sse/total;partial=(base_sse-sse)/base_sse;count=0
   for start in range(0,9999,500):
    star=hc2[:,None]*wild[codes,start:start+500];sq=np.sum(star*star,axis=0);proj0=np.sum((q0.T@star)**2,axis=0);proj=np.sum((qq.T@star)**2,axis=0);stat=(proj-proj0)/np.maximum(sq-proj0,1e-14);count+=int((stat>=partial-1e-14).sum())
   tag=dict(outcome=rr.outcome,label=rr.label,domain=rr.domain,layer=layer,n=len(q),provinces=g,predictors=len(terms),effective_parameters=qq.shape[1],baseline_R2=base_r2,R2=r2,adjusted_R2=1-(1-r2)*(len(q)-1)/(len(q)-qq.shape[1]),delta_adjusted_R2=(1-(1-r2)*(len(q)-1)/(len(q)-qq.shape[1]))-(1-(1-base_r2)*(len(q)-1)/(len(q)-q0.shape[1])),partial_R2=partial,partial_multiple_R=float(np.sqrt(max(0,partial))),p_wild=(count+1)/10000,wild_draws=9999)
   for province in groups:
    test=q.province.eq(province).to_numpy();train=~test;inner_groups=sorted(q.loc[train,'province'].unique());rng_inner=np.random.default_rng(SEED);shuffled=np.array(inner_groups,dtype=object);rng_inner.shuffle(shuffled);assignment={name:i%5 for i,name in enumerate(shuffled)};cv_errors=[]
    for split in range(5):
     validation=train&q.province.map(lambda k:assignment.get(k,-1)).eq(split).to_numpy();training=train&~validation;ip,im,isd=ridge_predict(a[training],a[validation],c[training],c[validation],yy[training]);errors=(yy[validation,None]-ip)**2
     for name in q.loc[validation,'province'].unique():cv_errors.append(errors[q.loc[validation,'province'].eq(name).to_numpy()].mean(axis=0))
    mse=np.mean(cv_errors,axis=0);chosen=int(np.argmin(mse));pp,mean,scale=ridge_predict(a[train],a[test],c[train],c[test],yy[train]);basepred=c[test]@np.linalg.lstsq(c[train],yy[train],rcond=None)[0]
    for bid,obs,pred,bp in zip(q.loc[test,'block_id'],yy[test],pp[:,chosen],basepred):predictions.append(dict(outcome=rr.outcome,layer=layer,held_out=province,block_id=bid,observed=obs,predicted=pred,baseline_predicted=bp,squared_error=(obs-pred)**2,baseline_squared_error=(obs-bp)**2,lambda_=LAMBDAS[chosen]))
    folds.append(dict(outcome=rr.outcome,layer=layer,held_out=province,training_ids=q.loc[train,'block_id'].tolist(),testing_ids=q.loc[test,'block_id'].tolist(),means=dict(zip(terms,mean)),SDs=dict(zip(terms,scale)),inner_province_split=assignment,inner_MSE=mse.tolist(),selected_lambda=float(LAMBDAS[chosen])))
   fits.append(tag)
  print('SCALE COMPARISON',rr.outcome,len(q),flush=True)
 f=pd.DataFrame(fits);f['q_layer_global']=multipletests(f.p_wild,method='fdr_bh')[1];cv=pd.DataFrame(predictions);summ=[]
 for (out,layer),z in cv.groupby(['outcome','layer']):
  m1=z.groupby('held_out').squared_error.mean().mean();m0=z.groupby('held_out').baseline_squared_error.mean().mean();summ.append(dict(outcome=out,layer=layer,prediction_R2_vs_control=1-m1/m0,province_RMSE_improvement=1-np.sqrt(m1/m0),block_RMSE_improvement=1-np.sqrt(z.squared_error.mean()/z.baseline_squared_error.mean()),province_equal_RMSE=float(np.sqrt(m1)),block_equal_RMSE=float(np.sqrt(z.squared_error.mean()))))
 f=f.merge(pd.DataFrame(summ),on=['outcome','layer'],validate='one_to_one');save(f,'scale_comparison.csv',subdir=subdir);save(cv,'scale_provincial_predictions.csv',subdir=subdir);save(pd.DataFrame(samples),'scale_common_samples.csv',subdir=subdir);save(pd.DataFrame(skips),'scale_unrun.csv',subdir=subdir);save_json(folds,'scale_training_audit.json.gz',subdir=subdir);ranking=[];rng=np.random.default_rng(SEED)
 for out,z in f.groupby('outcome'):
  best=z.sort_values('prediction_R2_vs_control',ascending=False).iloc[0];e=cv[cv.outcome.eq(out)].groupby(['held_out','layer']).squared_error.mean().unstack();others=[]
  for other in e.columns:
   if other==best.layer:continue
   diff=(e[other]-e[best.layer]).to_numpy();indices=rng.integers(0,len(diff),size=(4999,len(diff)));boot=diff[indices].mean(axis=1);lo,hi=np.quantile(boot,[.025,.975]);others.append(dict(other_layer=other,mean_MSE_advantage=float(diff.mean()),low=float(lo),high=float(hi)))
  ranking.append(dict(outcome=out,label=best.label,domain=best.domain,n=int(best.n),provinces=int(best.provinces),best_prediction_layer=best.layer,best_prediction_R2=best.prediction_R2_vs_control,validated_gain=bool(best.prediction_R2_vs_control>0),descriptive_fit_best=z.sort_values('delta_adjusted_R2',ascending=False).iloc[0].layer,clear_prediction_lead=bool(all(a['low']>0 for a in others)),pairwise_uncertainty=json.dumps(others,ensure_ascii=False)))
 save(pd.DataFrame(ranking),'scale_best_layer_by_outcome.csv',subdir=subdir);save_json(dict(outcomes=f.outcome.nunique(),models=len(f),prediction_fits=len(folds),global_layer_tests=len(f),primary_sample_counts=f.n.value_counts().to_dict(),no_crosslevel_allX_primary_model=True),'scale_manifest.json',subdir=subdir);print('THREE PARALLEL SCALE COMPARISONS COMPLETE',len(f),'models',flush=True)
if __name__=='__main__':main()
