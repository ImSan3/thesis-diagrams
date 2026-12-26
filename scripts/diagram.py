import xml.etree.ElementTree as E
S=E.SubElement
f=E.Element('mxfile')
def page(name,w,h):
 global r,boxes
 boxes=[]
 r=S(S(S(f,'diagram',name=name,id='p'+str(len(f))),'mxGraphModel',pageWidth=str(w),pageHeight=str(h),grid='0',background='#ffffff'),'root')
 S(r,'mxCell',id='0');S(r,'mxCell',id='1',parent='0')
def box(x,y,w,h,t,size=18,v=False):
 for a,b,c,d in boxes:
  if not (x+w/2<=a or a+c<=x-w/2 or y+h<=b or b+d<=y):raise ValueError(f'Overlap at {t}: {a,b,c,d}')
 boxes.append((x,y,w,h))
 i=str(len(r))
 z=S(r,'mxCell',id=i,parent='1',vertex='1',value='\n'.join(t) if v else t,style=f'rounded=0;fillColor=#ffffff;strokeColor=#000000;fontColor=#000000;fontFamily=宋体;fontSize={size};align=center;verticalAlign=middle;strokeWidth=1.4;')
 S(z,'mxGeometry',x=str(x-w/2),y=str(y),width=str(w),height=str(h),**{'as':'geometry'})
 boxes[-1]=(x-w/2,y,w,h)
 return i
def link(a,b):
 z=S(r,'mxCell',id=str(len(r)),parent='1',edge='1',source=a,target=b,style='edgeStyle=orthogonalEdgeStyle;rounded=0;endArrow=none;strokeColor=#000000;strokeWidth=1.4;exitX=0.5;exitY=1;entryX=0.5;entryY=0;jettySize=6;')
 S(z,'mxGeometry',relative='1',**{'as':'geometry'})
def node(x,y,t,w=180,h=42,shape='',s=17):
 i=box(x,y-h/2,w,h,t,s)
 r[-1].set('style',r[-1].get('style')+shape)
 return i
def tag(x,y,t,w=25):
 return node(x,y,t,w,20,'strokeColor=none;fillColor=none;',16)
def edge(a,b,ports='bt',pts=(),arr=True):
 d={'b':(.5,1),'t':(.5,0),'l':(0,.5),'r':(1,.5),'a':(.2,1),'c':(.8,1),'u':(.2,0),'v':(.8,0)}
 x,y=d[ports[0]];p,q=d[ports[1]]
 z=S(r,'mxCell',id=str(len(r)),parent='1',edge='1',source=a,target=b,style=f'rounded=0;endArrow={"block" if arr else "none"};strokeColor=#000000;strokeWidth=1.4;exitX={x};exitY={y};entryX={p};entryY={q};exitPerimeter=0;entryPerimeter=0;')
 g=S(z,'mxGeometry',relative='1',**{'as':'geometry'})
 if pts:
  m=S(g,'Array',**{'as':'points'})
  for x,y in pts:S(m,'mxPoint',x=str(x),y=str(y))
def seq(*a):
 for u,v in zip(a,a[1:]):edge(u,v)
def decision(x,y,t,w=184):return node(x,y,t,w,74,'rhombus;')
def end(x,y,t):return node(x,y,t,104,36,'rounded=1;arcSize=100;')
def tree(name,title,groups):
    """groups is a list of (heading, list of children)."""
    import re
    widths=[max(152,len(children)*41+8,len(heading)*21+38) for heading,children in groups]
    w=sum(widths)
    def lines(s):return re.findall(r'[a-zA-Z0-9]+|.',s)
    h=max(110,max(len(lines(t)) for _,children in groups for t in children)*22+20)
    page(name,w,187+h)
    top=node(w/2,30,title,max(234,len(title)*23+34),44,'',21)
    left=0
    for (heading,children),span in zip(groups,widths):
        x=left+span/2;left+=span
        m=node(x,115,heading,span-22,40,'',19)
        link(top,m)
        for j,t in enumerate(children):
            b=box(x+(j-(len(children)-1)/2)*41,174,32,h,'\n'.join(lines(t)),17)
            link(m,b)
def save(path):
    E.indent(f)
    E.ElementTree(f).write(str(path),encoding='utf-8',xml_declaration=True)
