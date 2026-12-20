import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
plt.rcParams["font.family"]="DejaVu Sans"
P=[("User","#FFF4CC","#B8860B"),("React UI","#DCEBFA","#2F6DB5"),("FastAPI\nai router","#DCEBFA","#2F6DB5"),
   ("AIAnalysis\nService","#DCEBFA","#2F6DB5"),("LLMService","#DCEBFA","#2F6DB5"),("Groq API","#EEEEEE","#777777"),
   ("clause_\nclassifier","#DCEBFA","#2F6DB5"),("grounding","#DCEBFA","#2F6DB5"),("PostgreSQL","#FFFFFF","#2F6DB5")]
n=len(P); W=1.55
X=[i*W for i in range(n)]
msgs=[ # (from,to,text,kind) kind: call/return
 (0,1,"1. Click \"Extract clauses\"","call"),
 (1,2,"2. POST /api/v1/ai/documents/{id}/extract-clauses (JWT)","call"),
 (2,3,"3. extract_clauses(db, id, user)","call"),
 (3,8,"4. Load document (access check), extracted_text","call"),
 (3,4,"5. extract_clauses(text)","call"),
 (4,5,"6. Classify, then one call per section (paced to tokens/min)","call"),
 (5,4,"7. JSON: parties, clauses with quotes","ret"),
 (4,7,"8. verify_quote: exact / close (>= 90) / not_found","call"),
 (4,3,"9. Verified clauses + coverage","ret"),
 (3,6,"10. find_clauses(text): passages over threshold","call"),
 (3,7,"11. Locate both; overlap >= half of shorter -> source ai / classifier / both","call"),
 (3,8,"12. Save AIAnalysis + AuditLog","call"),
 (3,2,"13. Result JSON","ret"),
 (2,1,"14. 200 OK","ret"),
 (1,0,"15. Clauses with source and verification status","ret"),
]
dy=0.62; top=0; H=len(msgs)*dy+2.6
fig,ax=plt.subplots(figsize=(15.5,H*0.78))
ax.set_xlim(-0.9,X[-1]+0.9); ax.set_ylim(-H-0.6,1.1); ax.axis("off")
for x,(name,f,c) in zip(X,P):
    ax.add_patch(FancyBboxPatch((x-0.62,0.1),1.24,0.8,boxstyle="round,pad=0.02",fc=f,ec=c,lw=1.3))
    ax.text(x,0.5,name,ha="center",va="center",fontsize=9.5)
    ax.plot([x,x],[0.1,-H+0.2],ls=(0,(4,3)),color="#999999",lw=0.9)
y=-0.5
for a,b,t,k in msgs:
    y-=dy
    xa,xb=X[a],X[b]
    ls="-" if k=="call" else (0,(5,3))
    ax.annotate("",xy=(xb,y),xytext=(xa,y),arrowprops=dict(arrowstyle="-|>" if k=="call" else "->",lw=1.1,color="#333333",ls=ls))
    ax.text(min(xa,xb)+0.08 if abs(xb-xa)>2.5 else (xa+xb)/2, y+0.07, t, ha="left" if abs(xb-xa)>2.5 else "center", va="bottom", fontsize=8.3, bbox=dict(fc="white",ec="none",pad=0.6))
# alt fragment
y-=dy*0.7
fy=y; fh=1.25
ax.add_patch(Rectangle((X[2]-0.3,fy-fh),X[8]-X[2]+0.9,fh,fill=False,ec="#B03A2E",lw=1.2))
ax.add_patch(Rectangle((X[2]-0.3,fy-0.32),0.75,0.32,fc="#B03A2E",ec="#B03A2E"))
ax.text(X[2]-0.27,fy-0.16,"alt",color="white",fontsize=8.5,va="center",weight="bold")
ax.text(X[2]+0.55,fy-0.16,"[LLM call fails: rate limit, quota or bad reply]",fontsize=8.3,va="center",color="#B03A2E", bbox=dict(fc="white",ec="none",pad=0.5))
ax.text(X[3]-0.5,fy-0.62,"Document status -> ANALYSIS_PAUSED or FAILED_QUOTA; result = classifier clauses (text patterns if no model file),",fontsize=8.1, bbox=dict(fc="white",ec="none",pad=0.5))
ax.text(X[3]-0.5,fy-0.92,"each quote still verified by grounding; saved and returned the same way (steps 12-15).",fontsize=8.1, bbox=dict(fc="white",ec="none",pad=0.5))
# legend
ly=-H-0.35
ax.text(-0.85,ly,"Legend:",fontsize=8.5,weight="bold")
ax.annotate("",xy=(0.6,ly+0.05),xytext=(0.0,ly+0.05),arrowprops=dict(arrowstyle="-|>",lw=1.1,color="#333"))
ax.text(0.7,ly,"call / request",fontsize=8.3)
ax.annotate("",xy=(2.6,ly+0.05),xytext=(2.0,ly+0.05),arrowprops=dict(arrowstyle="->",lw=1.1,color="#333",ls=(0,(5,3))))
ax.text(2.7,ly,"return / response",fontsize=8.3)
ax.plot([4.3,4.3],[ly-0.05,ly+0.25],ls=(0,(4,3)),color="#999")
ax.text(4.4,ly,"lifeline",fontsize=8.3)
ax.add_patch(Rectangle((5.4,ly-0.05),0.4,0.28,fill=False,ec="#B03A2E"))
ax.text(5.9,ly,"alt = alternative path when the condition in [ ] holds",fontsize=8.3)
ax.add_patch(Rectangle((9.6,ly-0.05),0.4,0.28,fc="#DCEBFA",ec="#2F6DB5")); ax.text(10.1,ly,"app component",fontsize=8.3)
ax.add_patch(Rectangle((11.5,ly-0.05),0.4,0.28,fc="#EEEEEE",ec="#777")); ax.text(12.0,ly,"external",fontsize=8.3)
plt.savefig("seq.png",dpi=200,bbox_inches="tight"); print("ok")
