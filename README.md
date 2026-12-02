# Reducción de ruido en voz con SVD y RPCA

Este proyecto prueba si el ruido del transporte público se puede quitar de una grabación de voz usando descomposiciones de bajo rango sobre el espectrograma. No usa redes neuronales ni detector de voz. La idea es que el ruido de estos lugares es bastante repetitivo, así que casi toda su energía queda en uno a tres valores singulares, mientras que la voz necesita unos diez.

Se comparan seis métodos:

- SVD con perfil de ruido: se saca la base de rango r de un tramo donde solo hay ruido y se resta de la mezcla lo que cae en esa base.
- SVD truncada: la aproximación de rango r de todo el espectrograma se toma como ruido.
- SVD por bloques: lo mismo que la anterior, pero en bloques de 1 a 2 segundos.
- RPCA por ALM inexacto (Lin, Chen y Ma, 2010), con λ = 1/√máx(F, T) como en Candès et al. (2011).
- MMSE-STSA (Ephraim y Malah, 1984), como línea base.
- Sustracción espectral (Boll, 1979; Berouti et al., 1979), como línea base.

El rango r se elige midiendo cuántos valores singulares del ruido solo juntan el 90 % de su energía.

## Instalación

Se necesita Python 3.10 o más nuevo. En Windows basta con abrir `iniciar.bat` y en Mac o Linux con correr `./iniciar.sh`. La primera vez crean un entorno virtual en `.venv`, instalan las librerías y abren la aplicación en el navegador.

También se puede hacer a mano:

```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

En Windows el paquete `pesq` se compila al instalarlo y pide las Microsoft C++ Build Tools. Si no están instaladas, se puede borrar esa línea de `requirements.txt`. La aplicación funciona igual y solo deja de mostrar PESQ.

Los audios de ejemplo vienen dentro del repositorio, así que no hace falta Internet.

## Uso

En la barra lateral se elige la señal. Con "Mezcla controlada" se toma una frase limpia y se le suma ruido de bus, metro, estación o tráfico a la SNR que uno quiera. Como se conoce la voz original, ahí sí se pueden calcular PESQ, STOI y SI-SDR. También se puede subir un audio propio o grabar con el micrófono. En ese caso el primer segundo se usa como ruido de referencia, por eso conviene no hablar al principio.

Los métodos se activan con los botones de arriba. Las pestañas muestran el resultado de cada método con su audio y sus métricas, la curva de energía de los valores singulares, la descomposición en ruido y voz, y los resultados del experimento completo con la prueba de Wilcoxon.

## Resultados

El experimento usa 12 frases, 3 ruidos (bus, metro y estación) y 4 niveles de SNR, o sea 144 mezclas. Las semillas son las mismas de la prueba de concepto de la ponencia, por eso los métodos que ya estaban dan los mismos números. Los datos completos están en `resultados/resultados_final.csv`.

SI-SDR promedio en dB:

| Método | -5 dB | 0 dB | 5 dB | 10 dB |
|:--|--:|--:|--:|--:|
| Sin procesar | -5,02 | 0,00 | 5,00 | 10,00 |
| Sustracción espectral | -2,62 | 2,72 | 7,43 | 12,62 |
| MMSE-STSA | -1,27 | 3,99 | 8,57 | 13,71 |
| SVD truncada r=1 | 2,65 | 5,29 | 4,96 | 5,46 |
| SVD truncada (r por energía) | 1,79 | 4,02 | 4,18 | 4,05 |
| SVD por bloques | 0,87 | 2,19 | 2,55 | 2,91 |
| SVD con perfil de ruido | 3,27 | 7,71 | 11,98 | 15,47 |
| RPCA | -3,44 | 1,50 | 5,26 | 8,25 |

La SVD con perfil de ruido tuvo la SI-SDR más alta en todas las SNR. Contra MMSE-STSA ganó por 2,4 a 3,4 dB (mediana) y la prueba de Wilcoxon dio p < 0,001 entre -5 y 5 dB. En 10 dB la diferencia ya no fue significativa (p = 0,09).

En PESQ quedó un poco por debajo de MMSE-STSA, con diferencias de 0,03 a 0,07. La STOI no subió con ningún método de bajo rango, así que esa parte de la hipótesis no se cumplió con estos datos.

La SVD truncada sobre la mezcla completa empeora cuando la SNR es alta. Cuando la voz es más fuerte que el ruido, la primera componente es la voz y termina restándose. Por eso funcionó mejor sacar la base del ruido solo. La SVD por bloques y el r por energía aplicados a la mezcla tampoco mejoraron frente a r = 1.

Hay que tener en cuenta que la voz está en inglés y el ruido no es de Bogotá. Además son solo 12 frases y la WER con Whisper todavía no se calculó.

Para repetir el experimento (tarda unos 3 minutos con 4 núcleos):

```bash
python -m realce_voz.experimento --salida resultados/resultados_final.csv
```

Las pruebas se corren con `pip install -r requirements-dev.txt` y luego `pytest`.

## Archivos

```
app.py                    interfaz en Streamlit
realce_voz/
  espectro.py             STFT de 512 muestras con avance de 128, a 16 kHz
  metodos.py              los seis métodos
  rango.py                energía acumulada y elección de r
  datos.py                carga de audio y mezclas a una SNR exacta
  metricas.py             PESQ, STOI y SI-SDR
  experimento.py          experimento completo y prueba de Wilcoxon
  graficas.py             gráficas
  interfaz.py             estilos de la aplicación
datos/ms-snsd/            audios de ejemplo en FLAC y su licencia
resultados/               resultados del experimento y de la ponencia
prueba_concepto/          código original de la prueba de concepto de la ponencia
tests/                    pruebas
```

## Datos

Los audios son de MS-SNSD (Reddy et al., 2019), que tiene licencia MIT. La copia de la licencia está en `datos/ms-snsd/LICENSE`. Se usaron las frases clnsp1, clnsp2 y clnsp10 a clnsp19 de `clean_test` y los ruidos Bus_1, Metro_1, Station_1 y Traffic_1 de `noise_train`. Se pasaron a FLAC sin cambiar las muestras.

## Referencias

Berouti, M., Schwartz, R. y Makhoul, J. (1979). Enhancement of speech corrupted by acoustic noise. ICASSP, 208-211.

Boll, S. F. (1979). Suppression of acoustic noise in speech using spectral subtraction. IEEE Transactions on Acoustics, Speech, and Signal Processing, 27(2), 113-120.

Candès, E. J., Li, X., Ma, Y. y Wright, J. (2011). Robust principal component analysis? Journal of the ACM, 58(3), artículo 11.

Ephraim, Y. y Malah, D. (1984). Speech enhancement using a minimum mean-square error short-time spectral amplitude estimator. IEEE Transactions on Acoustics, Speech, and Signal Processing, 32(6), 1109-1121.

Gavish, M. y Donoho, D. L. (2014). The optimal hard threshold for singular values is 4/√3. IEEE Transactions on Information Theory, 60(8), 5040-5053.

Le Roux, J., Wisdom, S., Erdogan, H. y Hershey, J. R. (2019). SDR – half-baked or well done? ICASSP, 626-630.

Lin, Z., Chen, M. y Ma, Y. (2010). The augmented Lagrange multiplier method for exact recovery of corrupted low-rank matrices. arXiv:1009.5055.

Martin, R. (2001). Noise power spectral density estimation based on optimal smoothing and minimum statistics. IEEE Transactions on Speech and Audio Processing, 9(5), 504-512.

Reddy, C. K. A., Beyrami, E., Pool, J., Cutler, R., Srinivasan, S. y Gehrke, J. (2019). A scalable noisy speech dataset and online subjective test framework. Interspeech, 1816-1820.

Rix, A. W., Beerends, J. G., Hollier, M. P. y Hekstra, A. P. (2001). Perceptual evaluation of speech quality (PESQ). ICASSP, 749-752.

Taal, C. H., Hendriks, R. C., Heusdens, R. y Jensen, J. (2011). An algorithm for intelligibility prediction of time-frequency weighted noisy speech. IEEE Transactions on Audio, Speech, and Language Processing, 19(7), 2125-2136.
