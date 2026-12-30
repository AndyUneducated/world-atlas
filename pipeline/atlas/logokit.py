"""The marks of the company logos (M309): each a function of two colours that draws in a 48 by 48 box.

pipeline/tools/logos.py puts a mark beside, above or without a wordmark, as world/registry/logos/*.yaml say for each
company; a company may also carry a mark of its own there (`svg`). A mark is flat and plain, as a real company's is:
no gradients, no outlines for their own sake, nothing cartoon-like.
"""
import math

def pol(cx,cy,r,a): return cx+r*math.cos(math.radians(a)),cy+r*math.sin(math.radians(a))
def poly(pts,**k): return '<path d="M'+' '.join(f'{x:.2f} {y:.2f}' for x,y in pts)+'Z"'+''.join(f' {a.replace("_","-")}="{v}"' for a,v in k.items())+'/>'
def star(cx,cy,R,r,n,rot=-90): return [pol(cx,cy,R if i%2==0 else r,rot+i*180/n) for i in range(2*n)]
M={}
def mark(f): M[f.__name__]=f; return f
@mark
def chev(a,b): return f'<path d="M6 38 20 24 6 10h9l14 14-14 14Z" fill="{a}"/><path d="M21 38 35 24 21 10h8l14 14-14 14Z" fill="{b}"/>'
@mark
def bars(a,b): return ''.join(f'<rect x="{8+i*9}" y="{36-8-i*6}" width="6" height="{8+i*6}" rx="1" fill="{a if i<3 else b}"/>' for i in range(4))
@mark
def arcs(a,b): return f'<g fill="none" stroke-linecap="butt" stroke-width="5"><path d="M8 40a8 8 0 0 1 8-8" stroke="{a}"/><path d="M8 29.5a18.500 18.500 0 0 1 18.500 18.500" stroke="{a}" transform="translate(0 -8)"/><path d="M8 11a29 29 0 0 1 29 29" stroke="{b}"/></g>'
@mark
def ribbons(a,b): return f'<g fill="none" stroke-linecap="round" stroke-width="5.500"><path d="M7 39C11 23 18 14 31 8" stroke="{a}"/><path d="M18 41c4-14 10-21 22-25" stroke="{b}"/><path d="M30 42c2-7 5-11 11-14" stroke="{a}" opacity=".55"/></g>'
@mark
def grid(a,b): return '<g fill="%s">'%a+''.join(f'<rect x="{7+k%3*12}" y="{7+k//3*12}" width="9" height="9" rx="1.500"/>' for k in range(9) if k!=2)+f'</g><rect x="31" y="7" width="9" height="9" rx="1.500" fill="{b}"/>'
@mark
def split(a,b): return f'<path d="M24 6a18 18 0 0 0 0 36Z" fill="{a}"/><path d="M27 9a18 18 0 0 1 0 36Z" fill="{b}" transform="translate(0 -3)"/>'
@mark
def cube(a,b): return poly([pol(24,24,19,-90),pol(24,24,19,-30),(24,24),pol(24,24,19,-150)],fill=a)+poly([pol(24,24,19,-30),pol(24,24,19,30),pol(24,24,19,90),(24,24)],fill=b)+poly([pol(24,24,19,-150),(24,24),pol(24,24,19,90),pol(24,24,19,150)],fill=a,opacity=".6")
@mark
def rings(a,b): return f'<g fill="none" stroke-width="5"><circle cx="18" cy="24" r="11.500" stroke="{a}"/><circle cx="30" cy="24" r="11.500" stroke="{b}"/><path d="M24 14.200a11.500 11.500 0 0 1 0 19.600" stroke="{a}"/></g>'
@mark
def pin(a,b): return ''.join(f'<path d="M24 24V6a12 12 0 0 1 12 12Z" fill="{a if i%2==0 else b}" transform="rotate({i*90} 24 24)"/>' for i in range(4))
@mark
def globe(a,b): return f'<g fill="none" stroke="{a}" stroke-width="2.200"><circle cx="24" cy="24" r="18"/><ellipse cx="24" cy="24" rx="8" ry="18"/><path d="M6 24h36M9 15h30M9 33h30"/></g><circle cx="37" cy="11" r="4" fill="{b}"/>'
@mark
def waves(a,b): return f'<g fill="none" stroke-linecap="round" stroke-width="4"><path d="M6 16c6-6 12 6 18 0s12 6 18 0" stroke="{a}"/><path d="M6 25c6-6 12 6 18 0s12 6 18 0" stroke="{a}"/><path d="M6 34c6-6 12 6 18 0s12 6 18 0" stroke="{b}"/></g>'
@mark
def peaks(a,b): return f'<path d="M3 39 19 11l8 14 5-8 13 22Z" fill="{a}"/><path d="M19 11l5.500 9.600-3 2.400-2.500-3-3 4-2-3.500Z" fill="#fff"/><path d="M3 39h42v3H3z" fill="{b}"/>'
@mark
def sunrise(a,b): return f'<path d="M8 32a16 16 0 0 1 32 0Z" fill="{b}"/><path d="M4 32h40v3H4zM9 38h30v2.500H9zM15 43h18v2H15z" fill="{a}"/>'
@mark
def star4(a,b): return f'<path d="M24 4c2 12 8 18 20 20-12 2-18 8-20 20-2-12-8-18-20-20 12-2 18-8 20-20Z" fill="{a}"/><circle cx="24" cy="24" r="4" fill="{b}"/>'
@mark
def starring(a,b): return f'<circle cx="24" cy="24" r="19" fill="{a}"/>'+poly(star(24,25,13,5.200,5),fill=b)
@mark
def crown(a,b): return f'<path d="M7 34 5 14l10 9 9-14 9 14 10-9-2 20Z" fill="{a}"/><rect x="7" y="36.500" width="34" height="4" rx="1" fill="{b}"/><circle cx="24" cy="7.500" r="2.400" fill="{b}"/>'
@mark
def shield(a,b): return f'<path d="M6 5h36v19c0 10-7.500 16.500-18 19.500C13.500 40.500 6 34 6 24Z" fill="{a}"/><path d="M6 5h18v38.500C13.500 40.500 6 34 6 24Z" fill="{b}" opacity=".9"/><path d="M12 12h24v3H12z" fill="#fff" opacity=".9"/>'
@mark
def anchor(a,b): return f'<g fill="none" stroke="{a}" stroke-width="3.400" stroke-linecap="round"><circle cx="24" cy="9.500" r="4"/><path d="M24 14v28M15 20h18"/><path d="M8 30c2 8 8 12 16 12s14-4 16-12"/></g>'
@mark
def sail(a,b): return f'<path d="M22 5c9 7 14 16 15 28H22Z" fill="{a}"/><path d="M19 12c-5 6-8 13-9 21h9Z" fill="{b}"/><path d="M6 36h36l-4 7H10Z" fill="{a}"/>'
@mark
def wing(a,b): return f'<path d="M4 30c14-1 26-8 40-22-4 12-11 20-22 25 4-4 6-6 8-9-8 5-16 7-26 6Z" fill="{a}"/><path d="M10 37c8 0 15-2 22-7-4 6-10 9-18 10Z" fill="{b}"/>'
@mark
def column(a,b): return f'<path d="M4 17 24 5l20 12v3H4Z" fill="{a}"/><path d="M9 23h5v14H9zM21.500 23h5v14h-5zM34 23h5v14h-5z" fill="{a}"/><path d="M4 39h40v4H4z" fill="{b}"/>'
@mark
def key(a,b): return f'<circle cx="15" cy="24" r="9" fill="none" stroke="{a}" stroke-width="4.500"/><path d="M24 24h20M36 24v7M42 24v5" fill="none" stroke="{a}" stroke-width="4.500" stroke-linecap="square"/><circle cx="15" cy="24" r="2.500" fill="{b}"/>'
@mark
def loop(a,b): return f'<path d="M24 24c-4-6-7-9-11-9a9 9 0 0 0 0 18c4 0 7-3 11-9Z" fill="none" stroke="{a}" stroke-width="4.500"/><path d="M24 24c4 6 7 9 11 9a9 9 0 0 0 0-18c-4 0-7 3-11 9Z" fill="none" stroke="{b}" stroke-width="4.500"/>'
@mark
def gem(a,b): return f'<path d="M12 8h24l8 11-20 23L4 19Z" fill="{a}"/><path d="M4 19h40M12 8l6 11 6 23 6-23 6-11M18 19 24 8l6 11" fill="none" stroke="#fff" stroke-width="1.400" stroke-linejoin="round" opacity=".85"/>'
@mark
def crescent(a,b): return f'<path d="M31 6a18.500 18.500 0 1 0 0 36 15 15 0 1 1 0-36Z" fill="{a}"/>'+poly(star(34,24,6.500,2.600,5),fill=b)
@mark
def beam(a,b): return f'<path d="M20 44 22 18h4l2 26Z" fill="{a}"/><rect x="19.500" y="11" width="9" height="7" fill="{a}"/><path d="M21 11l3-5 3 5Z" fill="{a}"/><path d="M28.500 13 45 7v13Z" fill="{b}" opacity=".9"/><path d="M19.500 13 3 7v13Z" fill="{b}" opacity=".45"/><rect x="14" y="44" width="20" height="2.500" fill="{a}"/>'
@mark
def compass(a,b): return f'<circle cx="24" cy="24" r="19" fill="none" stroke="{a}" stroke-width="2.200"/><path d="M24 6l5 18-5 18-5-18Z" fill="{a}"/><path d="M6 24l18-5 18 5-18 5Z" fill="{b}"/><circle cx="24" cy="24" r="2.200" fill="#fff"/>'
@mark
def tracks(a,b): return f'<path d="M10 44 20 4h3L16 44ZM38 44 28 4h-3l7 40Z" fill="{a}"/><path d="M12.500 36h23v3.500h-23zM15 26h18v3H15zM17 17h14v2.600H17zM18.800 9.500h10.400v2.200H18.800z" fill="{b}"/>'
@mark
def gear(a,b): return '<g fill="%s">'%a+''.join(f'<rect x="20.500" y="2.500" width="7" height="9" rx="1" transform="rotate({k*45} 24 24)"/>' for k in range(8))+f'</g><circle cx="24" cy="24" r="15" fill="{a}"/><circle cx="24" cy="24" r="7" fill="#fff"/><circle cx="24" cy="24" r="3.200" fill="{b}"/>'
@mark
def leaf(a,b): return f'<path d="M8 40C6 20 18 8 42 6c0 22-10 34-30 34Z" fill="{a}"/><path d="M8 42C16 30 24 22 36 14" fill="none" stroke="{b}" stroke-width="2.600" stroke-linecap="round"/>'
@mark
def flame(a,b): return f'<path d="M26 4c8 8 13 15 13 24 0 9-6.500 16-15 16S9 37 9 28c0-6 3-10 7-13 0 5 2 8 5 9 1-6 2-12 5-20Z" fill="{a}"/><path d="M24 26c4 4 6 7 6 10.500 0 4-2.700 6.500-6 6.500s-6-2.500-6-6.500c0-3.500 2-6.500 6-10.500Z" fill="{b}"/>'
@mark
def drop(a,b): return f'<path d="M24 4c9 11 14 19 14 26a14 14 0 0 1-28 0c0-7 5-15 14-26Z" fill="{a}"/><path d="M17 31a7 7 0 0 0 7 7" fill="none" stroke="{b}" stroke-width="3" stroke-linecap="round"/>'
@mark
def bridge(a,b): return f'<path d="M3 34h42v4H3z" fill="{a}"/><path d="M6 34a18 18 0 0 1 36 0" fill="none" stroke="{a}" stroke-width="4"/><path d="M12 34V24M18 34V19M24 34V16.500M30 34V19M36 34V24" stroke="{b}" stroke-width="2.200"/>'
@mark
def bolt(a,b): return f'<circle cx="24" cy="24" r="20" fill="{a}"/><path d="M27 6 14 26h8l-2 16 14-21h-8Z" fill="{b}"/>'
@mark
def wheat(a,b): return f'<path d="M24 44V14" stroke="{a}" stroke-width="2.600"/>'+''.join(f'<path d="M24 {36-i*7}c-7-1-10-5-10-10 6 0 9 4 10 10ZM24 {36-i*7}c7-1 10-5 10-10-6 0-9 4-10 10Z" fill="{a if i%2==0 else b}"/>' for i in range(4))+f'<path d="M24 14c-3-3-3-7 0-10 3 3 3 7 0 10Z" fill="{a}"/>'
@mark
def pine(a,b): return f'<path d="M24 4 34 18h-5l8 11h-6l8 10H9l8-10h-6l8-11h-5Z" fill="{a}"/><rect x="21.500" y="39" width="5" height="6" fill="{b}"/>'
@mark
def orbit(a,b): return f'<circle cx="24" cy="24" r="8" fill="{a}"/><ellipse cx="24" cy="24" rx="21" ry="8" fill="none" stroke="{a}" stroke-width="2.400" transform="rotate(-25 24 24)"/><circle cx="41" cy="14" r="3.400" fill="{b}"/>'
@mark
def turbine(a,b): return ''.join(f'<path d="M24 24C22 14 23 8 26 3c3 6 2 13-2 21Z" fill="{a}" transform="rotate({k*120} 24 24)"/>' for k in range(3))+f'<circle cx="24" cy="24" r="3.400" fill="{b}"/>'
@mark
def weave(a,b): return f'<g fill="none" stroke-width="6"><path d="M10 6v36M24 6v36M38 6v36" stroke="{a}"/><path d="M6 14h36M6 34h36" stroke="{b}"/><path d="M24 10v8M10 30v8M38 30v8" stroke="{a}"/></g>'
@mark
def skyline(a,b): return f'<path d="M5 42V24h8v18ZM15 42V12h9v30ZM26 42V19h8v23ZM36 42V28h7v14Z" fill="{a}"/><path d="M19.500 12V5" stroke="{b}" stroke-width="2.400"/><path d="M3 42h42v2.500H3z" fill="{b}"/>'
@mark
def cogstar(a,b): return '<g fill="%s">'%a+''.join(f'<rect x="21" y="1.500" width="6" height="8" transform="rotate({k*30} 24 24)"/>' for k in range(12))+f'</g><circle cx="24" cy="24" r="17" fill="{a}"/>'+poly(star(24,24.500,12,4.800,5),fill=b)
@mark
def chop(a,b): return f'<rect x="4" y="4" width="40" height="40" rx="3" fill="{a}"/><rect x="8" y="8" width="32" height="32" fill="none" stroke="{b}" stroke-width="1.400"/><path d="M14 14h8v8h-8zM26 14h8M26 18h8M26 22h8M14 26h20M14 30h8v4h-8zM26 30h8v4h-8z" fill="none" stroke="{b}" stroke-width="2.200"/>'
@mark
def arch(a,b): return f'<path d="M6 44V22a18 18 0 0 1 36 0v22h-9V23a9 9 0 0 0-18 0v21Z" fill="{a}"/><path d="M20.500 8.500 24 3l3.500 5.500Z" fill="{b}"/>'
@mark
def bow(a,b): return f'<path d="M24 4c6 10 12 20 14 32H10c2-12 8-22 14-32Z" fill="{a}"/><path d="M24 4v32" stroke="#fff" stroke-width="1.600"/><path d="M4 40c4 3 7 3 10 0s7-3 10 0 7 3 10 0 7-3 10 0" fill="none" stroke="{b}" stroke-width="3" stroke-linecap="round"/>'
@mark
def gantry(a,b): return f'<path d="M5 12h38v5H5z" fill="{a}"/><path d="M9 17h4.500v25H9zM34.500 17H39v25h-4.500z" fill="{a}"/><path d="M24 17v9" stroke="{a}" stroke-width="2"/><rect x="18" y="26" width="12" height="8" fill="{b}"/><path d="M4 42h40v3H4z" fill="{b}"/>'
@mark
def hexa(a,b): return poly([pol(24,24,20,-90+60*i) for i in range(6)],fill=a)+poly([pol(24,24,10.500,-90+60*i) for i in range(6)],fill="#fff")+poly([pol(24,24,5,-90+60*i) for i in range(6)],fill=b)
@mark
def stripes(a,b): return '<defs><clipPath id="sc"><circle cx="24" cy="24" r="20"/></clipPath></defs><g clip-path="url(#sc)">'+f'<rect width="48" height="48" fill="{a}"/>'+''.join(f'<rect x="0" y="{8+i*9}" width="48" height="4" fill="{b if i%2 else "#fff"}"/>' for i in range(4))+'</g>'
@mark
def eagle(a,b): return f'<path d="M24 10c2 0 3 1.500 3 3.500l15-4c-1 5-4 8-9 9.500l7 1c-2 4-6 6-11 6l3 4h-6l-2 12-2-12h-6l3-4c-5 0-9-2-11-6l7-1c-5-1.500-8-4.500-9-9.500l15 4c0-2 1-3.500 3-3.500Z" fill="{a}"/><circle cx="24" cy="13" r="1" fill="{b}"/>'
@mark
def tri(a,b): return f'<path d="M24 5 44 41H4Z" fill="{a}"/><path d="M24 19 34 37H14Z" fill="{b}"/>'
@mark
def circle3(a,b): return f'<circle cx="17" cy="18" r="11" fill="{a}"/><circle cx="31" cy="18" r="11" fill="{b}" opacity=".85"/><circle cx="24" cy="30" r="11" fill="{a}" opacity=".6"/>'
@mark
def arrowup(a,b): return f'<path d="M24 4 42 24H31v20H17V24H6Z" fill="{a}"/><path d="M17 36h14v3H17z" fill="{b}"/>'
