"""Optional in-process native SVG rasterizer. Uses installed librsvg/cairo; no pip or browser."""
import ctypes as C
import ctypes.util
import os
from pathlib import Path

class Rect(C.Structure):
    _fields_=[('x',C.c_double),('y',C.c_double),('width',C.c_double),('height',C.c_double)]

def load(name,soname):
    candidates=[C.util.find_library(name),str(Path(os.environ.get('PREFIX','/data/data/com.termux/files/usr'))/'lib'/('lib'+name+'.so')),soname,'lib'+name+'.so']
    for p in candidates:
        if p:
            try:return C.CDLL(p)
            except OSError:pass
    raise OSError('Native library unavailable: '+name)

def sig(lib,name,args,ret):
    f=getattr(lib,name);f.argtypes=args;f.restype=ret;return f

class Raster:
    def __init__(self):
        self.r=load('rsvg-2','librsvg-2.so.2');self.c=load('cairo','libcairo.so.2');self.g=load('gobject-2.0','libgobject-2.0.so.0');self.gl=load('glib-2.0','libglib-2.0.so.0');p=C.c_void_p;i=C.c_int;s=C.c_size_t
        self.new=sig(self.r,'rsvg_handle_new_from_data',[C.c_char_p,s,C.POINTER(p)],p)
        self.draw=sig(self.r,'rsvg_handle_render_document',[p,p,C.POINTER(Rect),C.POINTER(p)],i)
        self.surface=sig(self.c,'cairo_image_surface_create',[i,i,i],p);self.surface_status=sig(self.c,'cairo_surface_status',[p],i);self.context=sig(self.c,'cairo_create',[p],p);self.context_status=sig(self.c,'cairo_status',[p],i)
        self.png=sig(self.c,'cairo_surface_write_to_png',[p,C.c_char_p],i);self.destroy=sig(self.c,'cairo_destroy',[p],None);self.destroy_surface=sig(self.c,'cairo_surface_destroy',[p],None);self.unref=sig(self.g,'g_object_unref',[p],None);self.error_free=sig(self.gl,'g_error_free',[p],None)
    def render(self,svg,width,height,out):
        data=svg.encode('utf8') if isinstance(svg,str) else svg;err=C.c_void_p();h=self.new(data,len(data),C.byref(err))
        if not h:
            if err.value:self.error_free(err)
            raise ValueError('Native SVG parse failed')
        surface=ctx=None
        try:
            surface=self.surface(0,width,height);ctx=self.context(surface)
            if self.surface_status(surface)!=0 or self.context_status(ctx)!=0:raise ValueError('Native Cairo surface failed')
            rect=Rect(0,0,width,height);ok=self.draw(h,ctx,C.byref(rect),C.byref(err))
            if not ok or self.png(surface,os.fsencode(out))!=0:raise ValueError('Native SVG raster failed')
        finally:
            if err.value:self.error_free(err)
            if ctx:self.destroy(ctx)
            if surface:self.destroy_surface(surface)
            self.unref(h)
