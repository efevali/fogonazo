import bpy,sys,numpy as np
i=bpy.data.images.load(sys.argv[1]); i.colorspace_settings.name='Non-Color'; w,h=i.size; a=np.empty(w*h*i.channels,np.float32); i.pixels.foreach_get(a); np.save(sys.argv[2],a.reshape(h,w,-1)[::-1,:,:3].astype(np.float16))
