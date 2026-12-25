# Pruebas de imágenes hechas con código

Las fuentes de las dos pruebas del 23/12/2026, para retomarlas. No forman parte de la app ni son arte aprobado: las imágenes de la colección se mantienen.

## `gotas/`: gotas de lluvia en el vidrio

La animación que le gustó a Producto; sirve de base para la carrera de gotas (#70). Necesita Python (numpy, OpenCV, cairocffi), gcc y ffmpeg. Desde la carpeta:

```
python3 bg.py
gcc -O3 -march=native -ffast-math -fopenmp g.c -o g -lm
./g 400 330 1 | ffmpeg -y -f rawvideo -pix_fmt rgb24 -s 1920x1080 -r 30 -i - -c:v libx264 -crf 19 -pix_fmt yuv420p gotas.mp4
```

Los números de `g` son los cuadros de simulación previa, los cuadros del video y cada cuántos dibuja uno. Las gotas están en píxeles, a escala de primer plano: en otra escena hay que convertirlas (una gota real mide de 2 a 6 mm).

## `sala-3d/`: la sala en Blender

El resultado está en `resultado.jpg`. Tiene errores conocidos de geometría y escala (hojas dentro de la pared, almohadones dentro del sillón, gotas enormes): es un punto de partida, no un modelo para copiar. Necesita `pip install bpy`, numpy y OpenCV. Desde la carpeta:

```
python3 scene.py s=.5 spp=24 th=.1 out=prueba.exr
python3 e2n.py "$PWD/prueba.exr" prueba.npy
python3 dev.py prueba.npy prueba.jpg ev=.42 sat=.9 x=.7 vig=.5
```

`s` es el tamaño (1 = 1920 × 1072), `spp` las muestras y `b=x0,y0,x1,y1` renderiza solo una zona. La versión final (`s=1 w=2752 h=1536 spp=56 th=.05`) tardó unos 21 minutos. Algunas texturas de `t/` se hicieron con un programa que no se conservó: están solo como imagen.
