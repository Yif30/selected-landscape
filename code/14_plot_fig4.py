"""Render Fig. 4a–e and Fig. S2. Stage 18 computes the clustered intervals."""
import argparse
import csv
from pathlib import Path

import matplotlib.font_manager as fonts
import numpy as np
import pandas as pd
import pypdfium2 as pdf
from reportlab.pdfgen.canvas import Canvas
from reportlab.lib.colors import HexColor
from reportlab.pdfbase import pdfmetrics as fm
from reportlab.pdfbase.ttfonts import TTFont

from common import OUT, source_path
from plot_fig_s2 import plot_s2


def register_fonts():
    for family in ("Arial", "Liberation Sans", "DejaVu Sans"):
        try:
            paths = [fonts.findfont(fonts.FontProperties(family=family, weight=weight),
                                    fallback_to_default=False) for weight in ("normal", "bold")]
        except ValueError:
            continue
        for name, path in zip(("reg", "bold"), paths):
            fm.registerFont(TTFont(name, path))
        return


def plot_fig4(out_dir, data_dir):
    register_fonts()

    def read(path):
        with path.open(encoding="utf-8-sig", newline="") as stream:
            return list(csv.DictReader(stream))

    def table(letter):
        return read(source_path("results/SI/" + {
            "A": "TableS7A_jaccard_by_POI_density.csv",
            "B": "TableS7B_scene_and_exposure_pct.csv",
            "C": "TableS7C_focal_media_contributions.csv",
        }[letter]))

    def quart(row): return [float(row['Q'+str(i)]) for i in range(1,5)]
    ja,sh,contrib=[table(letter) for letter in 'ABC']
    assert [r['scene'] for r in ja]==['S1','S2','S3','S4']
    for i, row in enumerate(sh[:4], 1):
        assert row["measure"].endswith(f"(S{i}, % of screen time)")
    for row in sh[4:8]:
        row["measure"] = row["measure"].removesuffix(" (% of S2 exposure)")
    assert [r["measure"] for r in sh[4:8]] == [
        "S2: Landscape decoration", "S2: Architecture",
        "S2: Display facilities", "S2: Commercial signage"]
    assert all(r['indicator']=='log_area_heterogeneity' for r in sh[:8])
    def fig(name):return read(data_dir / (name + '.csv'))
    gains={(r['outcome'],r['layer']):r for r in fig('scale_comparison')}
    def city_rows(name):
        return [r for r in fig(name) if r['outcome']=='focal_media_share' and r['term'].startswith('city_')]
    net={r['term']:r for r in city_rows('Fig4e_net_effects')}
    parts={(r['term'],r['component']):float(r['effect_pp']) for r in city_rows('Fig4e_components')}
    cities=[('log_population','Population'),('log_gdp_total','Total GDP'),('urban_share','Urbanization rate'),('tertiary_share','Tertiary sector share'),('log_gdp_pc','GDP per capita'),('secondary_share','Secondary sector share'),('primary_share','Primary sector share')]
    assert set(net)=={'city_'+key for key,_ in cities}
    for item,idx in [('Digital production',0),('Performance',4)]:
        assert abs(parts['city_log_population',item]-float(contrib[idx]['contribution_pp_per_sd']))<1e-8
    ci = pd.read_csv(data_dir / "Fig4c_means_CI.csv")
    assert len(ci) == 16
    for row in sh[4:8]:
        group = ci[ci.category == row["measure"][4:]]
        assert group.quartile.tolist() == ["Q1", "Q2", "Q3", "Q4"]
        np.testing.assert_allclose(group.mean_pct, quart(row), atol=1e-8)
    W,H=510,507
    c=Canvas(str(out_dir / 'Fig4.pdf'),pagesize=(W,H))
    c.setTitle('Geographic variation in short-video representations of place')
    c.setAuthor('')
    ink='#192B36';gray='#435562';grid='#D8DFE2';paper='#FFFFFF'
    sc=['#497697','#AC6340','#6F8854','#836C94']
    blue='#447CA2';orange='#CE8143'
    def txt(x,y,s,size=7.5,co=ink,align='l',bold=False):
        font='bold' if bold else 'reg'
        tw=fm.stringWidth(s,font,size)
        # Allow slightly wider substitute fonts on systems without Arial.
        if align == 'l' and tw > W - x - 1:
            size *= (W - x - 1) / tw
            tw = fm.stringWidth(s, font, size)
        left=x-{'l':0,'c':tw/2,'r':tw}[align]
        assert left>0 and left+tw<W and 0<y<H,(left,s)
        c.setFillColor(HexColor(co));c.setFont(font,size)
        {'l':c.drawString,'c':c.drawCentredString,'r':c.drawRightString}[align](x,H-y,s)
    def ln(x,y,X,Y,col=grid,w=.45):
        c.setLineWidth(w);c.setStrokeColor(HexColor(col));c.line(x,H-y,X,H-Y)
    def rect(x,y,w,h,color):
        c.setFillColor(HexColor(color));c.rect(x,H-y-h,w,h,fill=1,stroke=0)
    def mark(x,y,col,r=2.5,shape=0):
        c.setLineWidth(.5);c.setFillColor(HexColor(col));c.setStrokeColor(HexColor(paper))
        if not shape:c.circle(x,H-y,r,fill=1,stroke=1)
        else:
            p=c.beginPath();v=[[],[(-1,-1),(1,-1),(1,1),(-1,1)],[(0,-1.32),(-1.2,1),(1.2,1)],[(0,-1.32),(-1.27,0),(0,1.32),(1.27,0)]][shape]
            for i,(a,b) in enumerate(v):(p.moveTo if not i else p.lineTo)(x+r*a,H-y-r*b)
            p.close();c.drawPath(p,stroke=1,fill=1)
    def title(x,y,key,h,sub):
        txt(x,y,key,11.5,ink,bold=True);txt(x+13,y,h,9.6,ink,bold=True);txt(x+13,y+12,sub,7.65,gray)
    def num(x,n=1):return f'{x:+.{n}f}'.replace('-','−')
    def mix(a,b,p):
        return '#' + ''.join(f'{round(int(a[i:i+2],16)*(1-p)+int(b[i:i+2],16)*p):02x}' for i in (1,3,5))
    # a: outcomes aligned to b–e, with feature shares calculated over all forms.
    title(4,12,'a','Predictive performance across geographic scales','Reduction in mean squared error relative to the video-count baseline in held-out provinces (%)')
    groups=[('Scene form',[('scene_S'+str(i),'S'+str(i)) for i in range(1,5)],30),
            ('Environmental exposure across all scenes',[('env_share_1','Architecture'),('env_share_4','Landscape\ndecoration'),('env_share_5','Commercial\nsignage'),('env_share_7','Display\nfacilities')],44),
            ('Focal behavior',[('focal_behavior_1','Digital\nproduction'),('focal_behavior_2','Performance'),('focal_media_share','Overall media\norientation')],46)]
    layers=[('邻近环境','Neighborhood'),('城市背景','City'),('省级背景','Province')]
    for j,(_,lab) in enumerate(layers):txt(61,83+16*j,lab,7.8,ink,'r')
    x=66
    for header,fields,width in groups:
        span=len(fields)*width
        txt(x+span/2,39,header,7.9,ink,'c',True);ln(x,43,x+span-1,43,'#8296A0',.6)
        for key,lab in fields:
            xx=x+width/2-.5
            names=lab.split('\n')
            for i,name in enumerate(names):
                txt(xx,58+(i-(len(names)-1)/2)*8.1,name,7.15,gray,'c')
            for j,(layer,_) in enumerate(layers):
                data=gains[key,layer]
                assert int(data['n'])==164
                v=100*float(data['prediction_R2_vs_control'])
                strength=min(1,abs(v)/24)**.92
                color=mix('#F4F6F6','#216761' if v>0 else '#B9583F',strength)
                rect(x,72+j*16,width-.9,15.1,color)
                txt(xx,82.5+j*16,num(v),8.05,paper if strength>.7 else ink,'c',True)
            x+=width
        x+=3
    ln(4,130,506,130,'#BFCBD0',.52)
    # b and c: matched building-footprint quartiles
    title(4,147,'b','Scene composition','Share of screen time by scene form (%)')
    title(253,147,'c','Features of curated local scenes','Share of environmental exposure within S2 (%)')
    title(4,328,'d','Similarity across provinces','Mean Jaccard similarity of environmental elements')
    title(236,328,'e','Focal activities across urban contexts','Media orientation in separate models for each city indicator')
    def axes(x,w,top,bot,maximum,ticks,fmt):
        X=lambda i:x+w*i/3
        Y=lambda a:bot-(bot-top)*a/maximum
        for a in ticks:
            y=Y(a);ln(x,y,x+w,y,grid if a else '#97A9B1');txt(x-5,y+2.4,fmt(a),7.2,gray,'r')
        for i in range(4):txt(X(i),bot+12,'Q'+str(i+1),7.55,gray,'c')
        return X,Y
    def series(X,Y,data,lab,col,sh,offset,marker=2.4):
        for j in range(3):ln(X(j),Y(data[j]),X(j+1),Y(data[j+1]),col,1.45)
        for j in range(4):
            # When nearly coincident, nest a smaller marker in the larger one.
            r=marker
            if lab=='S2 Curated local' and j==0: r=3.7
            if lab=='S3 Glocal' and j==0: r=2.0
            if lab=='S4 Global' and j==3: r=3.25
            if lab=='S2 Curated local' and j==3: r=1.9
            mark(X(j),Y(data[j]),col,r,sh)
        end=Y(data[-1]);ln(X(3)+3.5,end,X(3)+9,end+offset,col,.7)
        txt(X(3)+11,end+offset+2.5,lab,7.5,ink)
    def xlabel(x,y,s):txt(x,y,s,7.6,gray,'c')
    label='Variation in building footprint size (low to high)'
    for i in range(4):
        y=173+26*i;xx=23
        txt(xx-5,y+11.6,'Q'+str(i+1),7.6,ink,'r')
        assert abs(sum(quart(row)[i] for row in sh[:4])-100)<1e-6
        for j,row in enumerate(sh[:4]):
            a=quart(row)[i];width=a*205/100
            rect(xx,y,width-.5,18,sc[j])
            if j<2:txt(xx+width/2,y+11.8,f'{a:.1f}',8,paper,'c',j==1)
            xx+=width
    for x,s,col in zip([21,64,138,188],['S1 Local','S2 Curated local','S3 Glocal','S4 Global'],sc):
        rect(x,277,6,6,col);txt(x+8,282.6,s,7.25)
    xlabel(122,300,label)
    X,Y=axes(277,134,174,271,30,[0,10,20,30],str)
    # Each pair shares the same quartile, with small offsets for legibility.
    styles=[(5,'#426677',0,5,-3.7),(4,'#B8766D',1,-5,3.7),
            (7,'#B38338',3,-1,3.7),(6,'#775788',2,1,-3.7)]
    for i,cl,shape,dy,dx in styles:
        v=quart(sh[i])
        for j in range(3):
            ln(X(j)+dx,Y(v[j]),X(j+1)+dx,Y(v[j+1]),cl,1.22)
        end=Y(v[-1])
        ln(X(3)+dx+2.9,end,424,end+dy,cl,.65)
        txt(426,end+dy+2.5,sh[i]['measure'][4:],7.5,ink)
    for i,cl,shape,dy,dx in styles:
        for j,row in enumerate(ci.loc[ci.category==sh[i]['measure'][4:]].itertuples()):
            assert 0<row.low_pct<row.mean_pct<row.high_pct<30
            xx=X(j)+dx
            ln(xx,Y(row.low_pct),xx,Y(row.high_pct),cl,.77)
            for v in (row.low_pct,row.high_pct):ln(xx-1.85,Y(v),xx+1.85,Y(v),cl,.77)
            mark(xx,Y(row.mean_pct),cl,2.15,shape)
    xlabel(378,300,label)
    ln(4,311,506,311,'#BFCBD0',.52)
    # d: pairwise similarity within each POI-density quartile.
    X,Y=axes(26,130,362,464,.08,[0,.02,.04,.06,.08],lambda a:f'{a:.2f}')
    for i,lab,shape,dy in [(0,'S1 Local',0,0),(3,'S4 Global',1,5),(1,'S2 Curated local',3,-5),(2,'S3 Glocal',2,0)]:
        series(X,Y,quart(ja[i]),lab,sc[i],shape,dy)
    xlabel(117,495,'Neighborhood POI density (low to high)')
    # e: two oppositely signed components and the separate net estimate with its own CI.
    for x,col,lab in [(246,blue,'Digital production'),(321,orange,'Performance')]:
        rect(x,350,6.5,6.5,col);txt(x+9,356,lab,7.25)
    ln(389,353.4,402,353.4,ink,1);mark(395.5,353.4,ink,2,3)
    txt(405,356,'Net association (95% CI)',7.25)
    bar=lambda v:375+9.5*v
    pt=lambda v:462+9.5*v
    for transform in [bar,pt]:
        for v in [-4,0,4]:
            x=transform(v)
            ln(x,364,x,467,'#8A9AA1' if v==0 else '#E0E7E9',.68 if v==0 else .42)
            txt(x,479,str(v).replace('-','−'),7.1,gray,'c')
    for j,(key,lab) in enumerate(cities):
        key='city_'+key
        v=net[key];y=371+14.8*j
        assert int(v['n'])==179
        lo,hi,b=[float(v[k]) for k in ['low_pp','high_pp','estimate_pp']]
        dp,perf,other=[parts[key,comp] for comp in ['Digital production','Performance','Other']]
        assert abs(b-dp-perf-other)<1e-9 and abs(other)<.001 and dp*perf<0
        assert -4<lo<b<hi<4
        txt(323,y+2.5,lab,7.5,ink,'r')
        for val,color in [(dp,blue),(perf,orange)]:
            rect(min(bar(0),bar(val)),y-4.3,abs(bar(val)-bar(0)),8.6,color)
        ln(bar(0),y-4.3,bar(0),y+4.3,paper,.5)
        ln(pt(lo),y,pt(hi),y,ink,.85)
        for v in [lo,hi]:ln(pt(v),y-1.85,pt(v),y+1.85,ink,.75)
        mark(pt(b),y,ink,2.25,3)
    xlabel(375,495,'Percentage points per SD of each city indicator')
    c.save()

    with pdf.PdfDocument(str(out_dir / "Fig4.pdf")) as doc:
        doc[0].render(scale=3).to_pil().save(out_dir / "Fig4.png")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--data-dir", type=Path)
    parser.add_argument("--output", type=Path, default=OUT / "figures")
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=True)
    folder = args.data_dir or source_path("figure_data/Fig4/scale_comparison.csv").parent
    plot_fig4(args.output, folder)
    plot_s2(source_path("figure_data/FigS2/FigS2_associations.csv"), args.output)


if __name__ == "__main__":
    main()
