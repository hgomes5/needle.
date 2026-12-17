/* needle. 0.6.0 — curated technical profiles and offline recommendation engine.
 * Profile vectors are editorial ordinal descriptors, NOT measured dB or ratings.
 * No remote calls, no user tracking, no audio analysis or inferred mastering claims.
 */
(function(root){'use strict';
const signatures={neutral:{name:'Neutra',description:'Procura preservar o equilíbrio tonal e os timbres naturais.',curve:'M5 24 C30 24 65 24 95 24'},balanced:{name:'Balanceada',description:'Combina equilíbrio com algum corpo e energia adicionais.',curve:'M5 15 C22 15 30 25 48 24 S78 18 95 20'},vshape:{name:'V-Shape',description:'Dá maior destaque aos extremos do espectro em relação aos médios.',curve:'M5 8 C28 8 30 39 50 39 S73 8 95 8'}};
const r=(name,url)=>({name,url});
// bass, mids, treble, space: ordinal editorial tendencies, not cross-rig measurements.
const gear=[
{id:'hexa',name:'Truthear HEXA',type:'iem',signature:'neutral',driver:'1 DD + 3 BA',variant:'Analógico, configuração original',impedance:'20,5 Ω',sensitivity:'120 dB/Vrms',price:'60–90 €',v:[2,4,3,2],sound:'Tonalidade equilibrada, subgraves presentes e médios claros.',strength:'Naturalidade tonal e presença vocal.',limit:'Pode faltar impacto a quem prefere graves muito destacados; o encaixe influencia a resposta.',sources:[r('Squiglink — GadgetryTech (selecionar HEXA)','https://gadgetrytech.squig.link/'),r('GraphWorks — medições','https://graph.headphones.com/items/truthear/hexa'),r('Truthear — especificações','https://truthear.com/products/hexa')]},
{id:'d02',name:'LETSHUOER D02',type:'iem',signature:'neutral',driver:'Driver dinâmico',variant:'3,5 mm, sem DSP',impedance:'26 Ω',sensitivity:'108 dB (referência do fabricante)',price:'25–45 €',v:[1,4,4,2],sound:'Orientação neutra a brilhante, com foco nos médios e definição.',strength:'Vozes e instrumentos acústicos com presença.',limit:'Pode soar magro ou brilhante em gravações agressivas.',sources:[r('Headfonics — análise','https://headfonics.com/letshuoer-d02-review/'),r('LETSHUOER — especificações','https://letshuoer.net/products/letshuoer-d02')]},
{id:'ew300',name:'SIMGOT EW300',type:'iem',signature:'balanced',driver:'DD + planar + piezoelétrico',variant:'Analógico standard, nozzle prateado',impedance:'28 Ω',sensitivity:'121 dB/Vrms (nozzle prateado)',price:'60–90 €',v:[3,3,3,2],sound:'Graves com corpo e médios presentes; os filtros alteram a tonalidade.',strength:'Versatilidade para misturas com instrumentos e vozes.',limit:'A configuração dourada e as versões DSP/HBB não são a referência desta ficha.',sources:[r('Squiglink — GadgetryTech (EW300 Analog)','https://gadgetrytech.squig.link/'),r('Prime Audio — resposta em frequência','https://primeaudio.org/simgot-ew300-review/'),r('Mobile Audiophile — análise e filtros','https://mobileaudiophile.com/reviews/simgot-ew300-review/')]},
{id:'zero-red',name:'Truthear × Crinacle ZERO: RED',type:'iem',signature:'balanced',driver:'2 drivers dinâmicos',variant:'Sem adaptador de 10 Ω',impedance:'17,5 Ω',price:'45–70 €',v:[4,3,2,2],sound:'Subgraves reforçados com médios relativamente neutros e agudos controlados.',strength:'Extensão nos graves sem exigir uma assinatura muito brilhante.',limit:'Nozzle largo; o adaptador de impedância altera os graves.',sources:[r('Squiglink — GadgetryTech (ZERO RED)','https://gadgetrytech.squig.link/'),r('GraphWorks — medições','https://graph.headphones.com/items/truthear/zero-red'),r('Truthear — especificações','https://truthear.com/products/zero-red')]},
{id:'ea500lm',name:'SIMGOT EA500 LM',type:'iem',signature:'vshape',driver:'Driver dinâmico',variant:'Analógico, nozzle dourado de origem',impedance:'21 Ω',price:'70–110 €',v:[3,2,5,2],sound:'Apresentação energética, com ênfase nos médios superiores e agudos.',strength:'Ataque e presença instrumental.',limit:'Pode acentuar brilho e fadiga; a escolha do filtro faz diferença.',sources:[r('Squiglink — TheAudioStore (EA500LM)','https://theaudiostore.squig.link/'),r('Prime Audio — medições','https://primeaudio.org/simgot-ea500-lm-review/'),r('Audio Discourse — comparação dos filtros','https://www.audiodiscourse.com/2024/06/simgot-ea500lm-review.html')]},
{id:'delci',name:'Kefine Delci',type:'iem',signature:'vshape',driver:'Driver dinâmico',variant:'Delci original, não AE',price:'50–85 €',v:[5,2,2,2],sound:'Sonoridade quente e encorpada, com maior destaque dos graves.',strength:'Peso e impacto com agudos relativamente suaves.',limit:'Os médios podem parecer mais recuados; não é uma curva V simétrica.',sources:[r('Squiglink — GadgetryTech (Delci)','https://gadgetrytech.squig.link/'),r('Prime Audio — análise e medições','https://primeaudio.org/kefine-delci-review/')]},
{id:'shp9500',name:'Philips SHP9500',type:'headphone',signature:'neutral',driver:'Dinâmico · aberto',variant:'Almofadas originais',impedance:'32 Ω',sensitivity:'101 dB (valor publicado)',price:'70–120 €',v:[1,4,3,4],sound:'Apresentação aberta e médios naturais; subgraves relativamente limitados.',strength:'Audição de instrumentos acústicos e vozes em ambiente silencioso.',limit:'Fuga de som, ausência de isolamento e pouco impacto nos subgraves.',sources:[r('RTINGS — medições','https://www.rtings.com/headphones/reviews/philips/shp9500')]},
{id:'r30x',name:'Audio-Technica ATH-R30x',type:'headphone',signature:'neutral',driver:'Dinâmico · aberto',variant:'Almofadas originais',impedance:'36 Ω',sensitivity:'92 dB/mW',price:'90–130 €',v:[2,3,4,5],sound:'Apresentação aberta com energia nos extremos e alguma irregularidade tonal.',strength:'Escuta de arranjos instrumentais em ambiente silencioso.',limit:'Menor sensibilidade; pode precisar de uma saída com mais potência. Não é perfeitamente neutro.',sources:[r('GraphWorks — medições','https://graph.headphones.com/items/audio-technica/ath-r30x'),r('Audio-Technica — especificações','https://audio-technica.com.hk/index.php?lang=eng&op=productdetails&pid=1509')]},
{id:'k361',name:'AKG K361',type:'headphone',signature:'balanced',driver:'Dinâmico · fechado',variant:'Almofadas originais',impedance:'32 Ω',price:'80–120 €',v:[3,4,2,1],sound:'Equilíbrio tonal com extensão de graves e agudos relativamente controlados.',strength:'Versatilidade e preservação dos timbres numa construção fechada.',limit:'A vedação das almofadas influencia os graves; palco menos aberto.',sources:[r('RTINGS — medições','https://www.rtings.com/headphones/reviews/akg/k361')]},
{id:'jt1',name:'FiiO JT1',type:'headphone',signature:'balanced',driver:'Dinâmico · fechado',variant:'Almofadas originais',price:'55–85 €',v:[5,2,3,1],sound:'Graves destacados e apresentação com corpo.',strength:'Impacto rítmico e uma experiência de escuta encorpada.',limit:'O reforço de graves pode alterar a perceção dos médios.',sources:[r('GraphWorks — medições','https://graph.headphones.com/items/fiio/jt1'),r('DIY-Audio-Heaven — medições','https://diyaudioheaven.wordpress.com/measurements/jadeaudio/jt1/')]},
{id:'m40x',name:'Audio-Technica ATH-M40x',type:'headphone',signature:'vshape',driver:'Dinâmico · fechado',variant:'Almofadas originais',impedance:'35 Ω',price:'85–120 €',v:[3,3,4,1],sound:'Apresentação de monitorização fechada, com alguma energia nos extremos.',strength:'Ataque instrumental e isolamento passivo relativo.',limit:'Palco mais contido; a resposta varia com encaixe e almofadas.',sources:[r('RTINGS — medições','https://www.rtings.com/headphones/reviews/audio-technica/ath-m40x')]},
{id:'sr850',name:'Samson SR850',type:'headphone',signature:'vshape',driver:'Dinâmico · semiaberto',variant:'Almofadas originais',impedance:'32 Ω',sensitivity:'98 dB (valor publicado)',price:'35–60 €',v:[2,2,5,4],sound:'Apresentação relativamente brilhante e semiaberta.',strength:'Ênfase nos contornos instrumentais.',limit:'Agudos podem tornar-se cansativos; isolamento limitado.',sources:[r('RTINGS — medições','https://www.rtings.com/headphones/reviews/samson/sr850'),r('Samson — especificações','https://www.samsontech.com/products/headphones/sr-series/sr850/')]}];
const catalog=[...gear,...[
  {
    "id": "7hz-salnotes-zero",
    "name": "7Hz Salnotes Zero",
    "type": "iem",
    "signature": "balanced",
    "v": [
      2,
      4,
      3,
      2
    ],
    "sound": "Tonalidade equilibrada, com médios superiores presentes e agudos moderados.",
    "strength": "Tonalidade equilibrada, com médios superiores presentes e agudos moderados.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/year-end-budget-iem-round-up-7hz-salnotes-zero-kiwi-ears-cadenza-and-tin-hifi-c2-and-c3-impressions"
      }
    ]
  },
  {
    "id": "7hz-zero-2",
    "name": "7Hz Zero: 2",
    "type": "iem",
    "signature": "balanced",
    "v": [
      4,
      3,
      2,
      2
    ],
    "sound": "Mais corpo nos graves e presença nos agudos inferiores mais moderada do que no Zero original.",
    "strength": "Mais corpo nos graves e presença nos agudos inferiores mais moderada do que no Zero original.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://forum.headphones.com/t/7hz-salnotes-crinacle-zero-2-official-thread/22397"
      }
    ]
  },
  {
    "id": "7hz-timeless",
    "name": "7Hz Timeless",
    "type": "iem",
    "signature": "vshape",
    "v": [
      4,
      3,
      4,
      2
    ],
    "sound": "Graves reforçados e agudos com alguma irregularidade.",
    "strength": "Graves reforçados e agudos com alguma irregularidade.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Planar magnético",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/7hz-timeless-review-uncovering-a-real-hidden-gem"
      },
      {
        "name": "Referência complementar",
        "url": "https://headphones.com/blogs/reviews/7hz-timeless-review-all-its-hyped-up-to-be"
      }
    ]
  },
  {
    "id": "7hz-timeless-ii",
    "name": "7Hz Timeless II",
    "type": "iem"
  },
  {
    "id": "aful-explorer",
    "name": "AFUL Explorer",
    "type": "iem"
  },
  {
    "id": "aful-magicone",
    "name": "AFUL MagicOne",
    "type": "iem"
  },
  {
    "id": "aful-performer-5",
    "name": "AFUL Performer 5",
    "type": "iem"
  },
  {
    "id": "aful-performer-7",
    "name": "AFUL Performer 7",
    "type": "iem"
  },
  {
    "id": "artti-t10",
    "name": "ARTTI T10",
    "type": "iem"
  },
  {
    "id": "blon-bl-03",
    "name": "BLON BL-03",
    "type": "iem"
  },
  {
    "id": "dunu-titan-s",
    "name": "DUNU Titan S",
    "type": "iem"
  },
  {
    "id": "dunu-davinci",
    "name": "DUNU DaVinci",
    "type": "iem"
  },
  {
    "id": "dunu-sa6-mkii",
    "name": "DUNU SA6 MKII",
    "type": "iem"
  },
  {
    "id": "etymotic-er2xr",
    "name": "Etymotic ER2XR",
    "type": "iem",
    "signature": "neutral",
    "v": [
      2,
      4,
      2,
      1
    ],
    "sound": "Graves moderados, médios presentes e agudos relativamente suaves. Encaixe profundo.",
    "strength": "Graves moderados, médios presentes e agudos relativamente suaves. Encaixe profundo.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/buying-guides/the-best-iems-under-100-end-of-2026-edition"
      }
    ]
  },
  {
    "id": "etymotic-er4xr",
    "name": "Etymotic ER4XR",
    "type": "iem"
  },
  {
    "id": "fiio-jd7",
    "name": "FiiO JD7",
    "type": "iem"
  },
  {
    "id": "fiio-fh3",
    "name": "FiiO FH3",
    "type": "iem"
  },
  {
    "id": "fiio-fd5",
    "name": "FiiO FD5",
    "type": "iem"
  },
  {
    "id": "hisenior-mega5-est",
    "name": "Hisenior Mega5-EST",
    "type": "iem"
  },
  {
    "id": "kefine-klean",
    "name": "Kefine Klean",
    "type": "iem"
  },
  {
    "id": "kiwi-ears-cadenza",
    "name": "Kiwi Ears Cadenza",
    "type": "iem",
    "signature": "balanced",
    "v": [
      4,
      3,
      2,
      2
    ],
    "sound": "Graves com corpo e agudos médios mais suaves.",
    "strength": "Graves com corpo e agudos médios mais suaves.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/year-end-budget-iem-round-up-7hz-salnotes-zero-kiwi-ears-cadenza-and-tin-hifi-c2-and-c3-impressions"
      }
    ]
  },
  {
    "id": "kiwi-ears-quartet",
    "name": "Kiwi Ears Quartet",
    "type": "iem"
  },
  {
    "id": "kiwi-ears-quintet",
    "name": "Kiwi Ears Quintet",
    "type": "iem"
  },
  {
    "id": "kz-zs10-pro",
    "name": "KZ ZS10 Pro",
    "type": "iem"
  },
  {
    "id": "kz-zs10-pro-x",
    "name": "KZ ZS10 Pro X",
    "type": "iem"
  },
  {
    "id": "kz-castor",
    "name": "KZ Castor",
    "type": "iem"
  },
  {
    "id": "letshuoer-s12",
    "name": "LETSHUOER S12",
    "type": "iem",
    "signature": "vshape",
    "v": [
      3,
      2,
      5,
      2
    ],
    "sound": "Tonalidade enérgica, com agudos marcados e médios inferiores relativamente recuados.",
    "strength": "Tonalidade enérgica, com agudos marcados e médios inferiores relativamente recuados.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Planar magnético",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/letshuoer-s12-planar-take-two"
      }
    ]
  },
  {
    "id": "letshuoer-s12-pro",
    "name": "LETSHUOER S12 Pro",
    "type": "iem"
  },
  {
    "id": "moondrop-chu-ii",
    "name": "Moondrop CHU II",
    "type": "iem",
    "signature": "balanced",
    "v": [
      3,
      3,
      3,
      2
    ],
    "sound": "Equilíbrio nos graves e médios, com alguma energia nos agudos.",
    "strength": "Equilíbrio nos graves e médios, com alguma energia nos agudos.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Analógico, não DSP",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.soundguys.com/moondrop-chu-ii-review-104977/"
      },
      {
        "name": "Referência complementar",
        "url": "https://moondroplab.com/en-products/chu-ii"
      }
    ]
  },
  {
    "id": "moondrop-aria",
    "name": "Moondrop Aria",
    "type": "iem"
  },
  {
    "id": "moondrop-aria-2",
    "name": "Moondrop Aria 2",
    "type": "iem",
    "signature": "balanced",
    "v": [
      3,
      3,
      3,
      2
    ],
    "sound": "Graves moderados, médios claros e boa extensão dos agudos.",
    "strength": "Graves moderados, médios claros e boa extensão dos agudos.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.soundguys.com/moondrop-aria-2-review-126391/"
      },
      {
        "name": "Referência complementar",
        "url": "https://reference-audio-analyzer.pro/en/report/hp/moondrop-aria-2.php"
      }
    ]
  },
  {
    "id": "moondrop-kato",
    "name": "Moondrop KATO",
    "type": "iem"
  },
  {
    "id": "moondrop-blessing-3",
    "name": "Moondrop Blessing 3",
    "type": "iem",
    "signature": "neutral",
    "v": [
      2,
      4,
      4,
      2
    ],
    "sound": "Subgraves com extensão e menos peso nos graves médios; médios superiores presentes.",
    "strength": "Subgraves com extensão e menos peso nos graves médios; médios superiores presentes.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "2 DD + 4 BA",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/moondrop-blessing-3-review"
      }
    ]
  },
  {
    "id": "moondrop-dusk",
    "name": "Moondrop DUSK",
    "type": "iem"
  },
  {
    "id": "moondrop-variations",
    "name": "Moondrop Variations",
    "type": "iem",
    "signature": "balanced",
    "v": [
      4,
      4,
      3,
      2
    ],
    "sound": "Subgraves destacados, com pouco reforço nos graves médios e médios claros.",
    "strength": "Subgraves destacados, com pouco reforço nos graves médios e médios claros.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "DD + BA + EST",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/moondrop-variations-review"
      }
    ]
  },
  {
    "id": "sennheiser-ie-200",
    "name": "Sennheiser IE 200",
    "type": "iem",
    "signature": "balanced",
    "v": [
      3,
      3,
      3,
      2
    ],
    "sound": "Tonalidade ligeiramente em V, com graves equilibrados e médios razoavelmente presentes.",
    "strength": "Tonalidade ligeiramente em V, com graves equilibrados e médios razoavelmente presentes.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Pontas originais com vedação adequada",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/sennheiser-ie-200-review-its-affordable-but-is-it-good"
      },
      {
        "name": "Referência complementar",
        "url": "https://headphones.com/blogs/reviews/sennheiser-ie200-review"
      }
    ]
  },
  {
    "id": "sennheiser-ie-300",
    "name": "Sennheiser IE 300",
    "type": "iem"
  },
  {
    "id": "sennheiser-ie-600",
    "name": "Sennheiser IE 600",
    "type": "iem",
    "signature": "vshape",
    "v": [
      4,
      3,
      5,
      2
    ],
    "sound": "Graves com impacto e agudos cintilantes, que podem ser intensos.",
    "strength": "Graves com impacto e agudos cintilantes, que podem ser intensos.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://headphones.com/blogs/reviews/sennheiser-ie600-review"
      },
      {
        "name": "Referência complementar",
        "url": "https://headphones.com/blogs/reviews/sennheiser-ie-600-comparative-review-a-cheaper-ie-900"
      }
    ]
  },
  {
    "id": "sennheiser-ie-900",
    "name": "Sennheiser IE 900",
    "type": "iem",
    "signature": "vshape",
    "v": [
      5,
      2,
      5,
      2
    ],
    "sound": "Extensão nos graves e agudos, com médios relativamente recuados.",
    "strength": "Extensão nos graves e agudos, com médios relativamente recuados.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://forum.headphones.com/t/sennheiser-ie-900-review-this-is-the-bass-ive-been-looking-for/22736"
      },
      {
        "name": "Referência complementar",
        "url": "https://headphones.com/blogs/reviews/sennheiser-ie-600-comparative-review-a-cheaper-ie-900"
      }
    ]
  },
  {
    "id": "shure-se215",
    "name": "Shure SE215",
    "type": "iem"
  },
  {
    "id": "shure-se535",
    "name": "Shure SE535",
    "type": "iem"
  },
  {
    "id": "simgot-ew200",
    "name": "SIMGOT EW200",
    "type": "iem",
    "signature": "balanced",
    "v": [
      3,
      4,
      4,
      2
    ],
    "sound": "Médios claros, graves definidos e agudos com presença.",
    "strength": "Médios claros, graves definidos e agudos com presença.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.headphoneer.com/simgot-ew200-review/"
      },
      {
        "name": "Referência complementar",
        "url": "https://tunoglabs.com/reviews/simgot-ew200/"
      }
    ]
  },
  {
    "id": "tangzu-wan-er-s-g",
    "name": "TANGZU Wan'er S.G",
    "type": "iem",
    "signature": "balanced",
    "v": [
      3,
      4,
      2,
      2
    ],
    "sound": "Corpo nos graves e agudos mais suaves; apresentação vocal agradável.",
    "strength": "Corpo nos graves e agudos mais suaves; apresentação vocal agradável.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico",
    "variant": "Configuração original, sem equalização",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.soundguys.com/tangzu-waner-s-g-review-115508/"
      },
      {
        "name": "Referência complementar",
        "url": "https://reference-audio-analyzer.pro/en/report/hp/tangzu-waner-s-g.php"
      }
    ]
  },
  {
    "id": "tangzu-wan-er-s-g-2",
    "name": "TANGZU Wan'er S.G 2",
    "type": "iem"
  },
  {
    "id": "tanchjim-one",
    "name": "Tanchjim ONE",
    "type": "iem"
  },
  {
    "id": "tanchjim-origin",
    "name": "Tanchjim Origin",
    "type": "iem"
  },
  {
    "id": "thieaudio-hype-4",
    "name": "THIEAUDIO Hype 4",
    "type": "iem"
  },
  {
    "id": "thieaudio-monarch-mkiii",
    "name": "THIEAUDIO Monarch MKIII",
    "type": "iem"
  },
  {
    "id": "truthear-hola",
    "name": "Truthear HOLA",
    "type": "iem"
  },
  {
    "id": "truthear-zero",
    "name": "Truthear ZERO",
    "type": "iem"
  },
  {
    "id": "truthear-nova",
    "name": "Truthear NOVA",
    "type": "iem"
  },
  {
    "id": "akg-k52",
    "name": "AKG K52",
    "type": "headphone"
  },
  {
    "id": "akg-k92",
    "name": "AKG K92",
    "type": "headphone"
  },
  {
    "id": "akg-k240-studio",
    "name": "AKG K240 Studio",
    "type": "headphone"
  },
  {
    "id": "akg-k371",
    "name": "AKG K371",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      4,
      3,
      3,
      1
    ],
    "sound": "Extensão nos graves e equilíbrio geral, em construção fechada.",
    "strength": "Extensão nos graves e equilíbrio geral, em construção fechada.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · fechado",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/akg/k371"
      }
    ]
  },
  {
    "id": "akg-k612-pro",
    "name": "AKG K612 Pro",
    "type": "headphone"
  },
  {
    "id": "akg-k702",
    "name": "AKG K702",
    "type": "headphone"
  },
  {
    "id": "akg-k712-pro",
    "name": "AKG K712 Pro",
    "type": "headphone"
  },
  {
    "id": "audeze-lcd-2",
    "name": "Audeze LCD-2",
    "type": "headphone"
  },
  {
    "id": "audeze-lcd-x",
    "name": "Audeze LCD-X",
    "type": "headphone"
  },
  {
    "id": "audio-technica-ath-m20x",
    "name": "Audio-Technica ATH-M20x",
    "type": "headphone"
  },
  {
    "id": "audio-technica-ath-m30x",
    "name": "Audio-Technica ATH-M30x",
    "type": "headphone"
  },
  {
    "id": "audio-technica-ath-m50x",
    "name": "Audio-Technica ATH-M50x",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      4,
      3,
      3,
      1
    ],
    "sound": "Apresentação fechada com energia nos graves e equilíbrio geral.",
    "strength": "Apresentação fechada com energia nos graves e equilíbrio geral.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · fechado",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/audio-technica/ath-m50x"
      }
    ]
  },
  {
    "id": "audio-technica-ath-r50x",
    "name": "Audio-Technica ATH-R50x",
    "type": "headphone"
  },
  {
    "id": "audio-technica-ath-r70x",
    "name": "Audio-Technica ATH-R70x",
    "type": "headphone"
  },
  {
    "id": "aune-ar5000",
    "name": "Aune AR5000",
    "type": "headphone"
  },
  {
    "id": "beyerdynamic-dt-770-pro",
    "name": "Beyerdynamic DT 770 Pro",
    "type": "headphone",
    "signature": "vshape",
    "v": [
      4,
      2,
      5,
      1
    ],
    "sound": "Graves com impacto e agudos destacados, com construção fechada.",
    "strength": "Graves com impacto e agudos destacados, com construção fechada.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · fechado",
    "variant": "Referência: 250 Ω, almofadas de origem; outras versões podem variar",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/beyerdynamic/dt-770-pro"
      }
    ]
  },
  {
    "id": "beyerdynamic-dt-880-pro",
    "name": "Beyerdynamic DT 880 Pro",
    "type": "headphone"
  },
  {
    "id": "beyerdynamic-dt-990-pro",
    "name": "Beyerdynamic DT 990 Pro",
    "type": "headphone",
    "signature": "vshape",
    "v": [
      3,
      2,
      5,
      4
    ],
    "sound": "Agudos enérgicos e apresentação aberta.",
    "strength": "Agudos enérgicos e apresentação aberta.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · aberto",
    "variant": "Referência: 250 Ω, almofadas de origem; outras versões podem variar",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/beyerdynamic/dt-990-pro"
      }
    ]
  },
  {
    "id": "beyerdynamic-dt-700-pro-x",
    "name": "Beyerdynamic DT 700 Pro X",
    "type": "headphone"
  },
  {
    "id": "beyerdynamic-dt-900-pro-x",
    "name": "Beyerdynamic DT 900 Pro X",
    "type": "headphone"
  },
  {
    "id": "beyerdynamic-dt-1990-pro",
    "name": "Beyerdynamic DT 1990 Pro",
    "type": "headphone"
  },
  {
    "id": "fiio-ft1",
    "name": "FiiO FT1",
    "type": "headphone"
  },
  {
    "id": "fiio-ft1-pro",
    "name": "FiiO FT1 Pro",
    "type": "headphone"
  },
  {
    "id": "fiio-ft3",
    "name": "FiiO FT3",
    "type": "headphone"
  },
  {
    "id": "focal-azurys",
    "name": "Focal Azurys",
    "type": "headphone"
  },
  {
    "id": "focal-clear-mg",
    "name": "Focal Clear Mg",
    "type": "headphone"
  },
  {
    "id": "focal-hadenys",
    "name": "Focal Hadenys",
    "type": "headphone"
  },
  {
    "id": "grado-sr60x",
    "name": "Grado SR60x",
    "type": "headphone"
  },
  {
    "id": "grado-sr80x",
    "name": "Grado SR80x",
    "type": "headphone"
  },
  {
    "id": "hifiman-he400se",
    "name": "HiFiMAN HE400se",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      3,
      4,
      4
    ],
    "sound": "Resposta global equilibrada, com alguma energia nos agudos.",
    "strength": "Resposta global equilibrada, com alguma energia nos agudos.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Planar magnético · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/hifiman/he400se"
      }
    ]
  },
  {
    "id": "hifiman-sundara",
    "name": "HiFiMAN Sundara",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      4,
      3,
      4
    ],
    "sound": "Tonalidade próxima do equilíbrio, mais suave do que o HE400se.",
    "strength": "Tonalidade próxima do equilíbrio, mais suave do que o HE400se.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Planar magnético · aberto",
    "variant": "Revisão de 2020, almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/hifiman/sundara-2020"
      }
    ]
  },
  {
    "id": "hifiman-edition-xs",
    "name": "HiFiMAN Edition XS",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      4,
      4,
      5
    ],
    "sound": "Equilíbrio tonal com tendência brilhante e apresentação aberta.",
    "strength": "Equilíbrio tonal com tendência brilhante e apresentação aberta.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Planar magnético · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/hifiman/edition-xs"
      }
    ]
  },
  {
    "id": "hifiman-ananda",
    "name": "HiFiMAN Ananda",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      4,
      4,
      5
    ],
    "sound": "Equilíbrio geral com apresentação aberta e brilho moderado.",
    "strength": "Equilíbrio geral com apresentação aberta e brilho moderado.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Planar magnético · aberto",
    "variant": "Ananda original (não Nano/Stealth), almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/hifiman/ananda"
      }
    ]
  },
  {
    "id": "hifiman-arya-stealth",
    "name": "HiFiMAN Arya Stealth",
    "type": "headphone"
  },
  {
    "id": "hifiman-arya-organic",
    "name": "HiFiMAN Arya Organic",
    "type": "headphone"
  },
  {
    "id": "koss-porta-pro",
    "name": "Koss Porta Pro",
    "type": "headphone"
  },
  {
    "id": "koss-kph30i",
    "name": "Koss KPH30i",
    "type": "headphone"
  },
  {
    "id": "koss-ksc75",
    "name": "Koss KSC75",
    "type": "headphone"
  },
  {
    "id": "meze-audio-99-classics",
    "name": "Meze Audio 99 Classics",
    "type": "headphone"
  },
  {
    "id": "meze-audio-99-neo",
    "name": "Meze Audio 99 Neo",
    "type": "headphone"
  },
  {
    "id": "meze-audio-109-pro",
    "name": "Meze Audio 109 Pro",
    "type": "headphone"
  },
  {
    "id": "philips-shp9600",
    "name": "Philips SHP9600",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      3,
      3,
      2,
      4
    ],
    "sound": "Apresentação aberta e tonalidade mais quente do que o SHP9500.",
    "strength": "Apresentação aberta e tonalidade mais quente do que o SHP9500.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/philips/shp9600"
      }
    ]
  },
  {
    "id": "philips-fidelio-x2hr",
    "name": "Philips Fidelio X2HR",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      3,
      3,
      3,
      4
    ],
    "sound": "Apresentação aberta, com algum corpo nos graves e energia instrumental.",
    "strength": "Apresentação aberta, com algum corpo nos graves e energia instrumental.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/philips/fidelio-x2hr"
      }
    ]
  },
  {
    "id": "philips-fidelio-x3",
    "name": "Philips Fidelio X3",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      2,
      3,
      4,
      4
    ],
    "sound": "Apresentação aberta com agudos presentes e graves moderados.",
    "strength": "Apresentação aberta com agudos presentes e graves moderados.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/philips/fidelio-x3"
      }
    ]
  },
  {
    "id": "sennheiser-hd-280-pro",
    "name": "Sennheiser HD 280 Pro",
    "type": "headphone"
  },
  {
    "id": "sennheiser-hd-560s",
    "name": "Sennheiser HD 560S",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      4,
      4,
      4
    ],
    "sound": "Equilíbrio tonal com alguma energia nos agudos e construção aberta.",
    "strength": "Equilíbrio tonal com alguma energia nos agudos e construção aberta.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-560s"
      }
    ]
  },
  {
    "id": "sennheiser-hd-599",
    "name": "Sennheiser HD 599",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      3,
      4,
      2,
      4
    ],
    "sound": "Médios naturais e tonalidade ligeiramente quente, com extensão limitada nos subgraves.",
    "strength": "Médios naturais e tonalidade ligeiramente quente, com extensão limitada nos subgraves.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-599"
      }
    ]
  },
  {
    "id": "sennheiser-hd-600",
    "name": "Sennheiser HD 600",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      1,
      4,
      3,
      4
    ],
    "sound": "Médios naturais e graves profundos menos destacados.",
    "strength": "Médios naturais e graves profundos menos destacados.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-600"
      }
    ]
  },
  {
    "id": "sennheiser-hd-650",
    "name": "Sennheiser HD 650",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      4,
      2,
      4
    ],
    "sound": "Médios presentes e apresentação mais suave nos agudos.",
    "strength": "Médios presentes e apresentação mais suave nos agudos.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-650"
      }
    ]
  },
  {
    "id": "sennheiser-hd-6xx",
    "name": "Sennheiser HD 6XX",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      2,
      4,
      2,
      4
    ],
    "sound": "Vozes presentes, agudos suaves e pouco reforço dos subgraves.",
    "strength": "Vozes presentes, agudos suaves e pouco reforço dos subgraves.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-6xx"
      }
    ]
  },
  {
    "id": "sennheiser-hd-58x",
    "name": "Sennheiser HD 58X",
    "type": "headphone",
    "signature": "balanced",
    "v": [
      3,
      4,
      2,
      4
    ],
    "sound": "Tonalidade ligeiramente quente e médios presentes.",
    "strength": "Tonalidade ligeiramente quente e médios presentes.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-58x-jubilee"
      }
    ]
  },
  {
    "id": "sennheiser-hd-620s",
    "name": "Sennheiser HD 620S",
    "type": "headphone"
  },
  {
    "id": "sennheiser-hd-660s2",
    "name": "Sennheiser HD 660S2",
    "type": "headphone"
  },
  {
    "id": "sennheiser-hd-800-s",
    "name": "Sennheiser HD 800 S",
    "type": "headphone",
    "signature": "neutral",
    "v": [
      1,
      4,
      3,
      5
    ],
    "sound": "Apresentação aberta e espaçosa, com pouco reforço dos graves.",
    "strength": "Apresentação aberta e espaçosa, com pouco reforço dos graves.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · aberto",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sennheiser/hd-800-s"
      }
    ]
  },
  {
    "id": "shure-srh440a",
    "name": "Shure SRH440A",
    "type": "headphone"
  },
  {
    "id": "shure-srh840a",
    "name": "Shure SRH840A",
    "type": "headphone"
  },
  {
    "id": "sony-mdr-7506",
    "name": "Sony MDR-7506",
    "type": "headphone",
    "signature": "vshape",
    "v": [
      2,
      3,
      5,
      1
    ],
    "sound": "Apresentação brilhante, com destaque para os contornos das vozes e instrumentos.",
    "strength": "Apresentação brilhante, com destaque para os contornos das vozes e instrumentos.",
    "limit": "A resposta pode variar com o encaixe e a configuração.",
    "driver": "Dinâmico · fechado",
    "variant": "Almofadas originais",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/sony/mdr-7506"
      }
    ]
  },
  {
    "id": "sony-mdr-mv1",
    "name": "Sony MDR-MV1",
    "type": "headphone"
  },
  {
    "id": "superlux-hd681",
    "name": "Superlux HD681",
    "type": "headphone",
    "signature": "vshape",
    "v": [
      3,
      2,
      5,
      4
    ],
    "sound": "Apresentação semiaberta com graves presentes e agudos destacados.",
    "strength": "Apresentação semiaberta com graves presentes e agudos destacados.",
    "limit": "O encaixe e a configuração podem alterar a resposta.",
    "driver": "Dinâmico · semiaberto",
    "variant": "HD681 original, não EVO",
    "sources": [
      {
        "name": "Referência técnica — análise e medições",
        "url": "https://www.rtings.com/headphones/reviews/superlux/hd-681"
      }
    ]
  },
  {
    "id": "superlux-hd660",
    "name": "Superlux HD660",
    "type": "headphone"
  },
  {
    "id": "superlux-hd668b",
    "name": "Superlux HD668B",
    "type": "headphone"
  }
]];
const normalize=x=>String(x??'').normalize('NFD').replace(/\p{M}/gu,'').toLowerCase();
const urlOK=x=>{try{return new URL(x).protocol==='https:'}catch{return false}};
// Rules describe a listening preference for a genre, never the measured acoustics of a record.
const rules=[
{re:/\b(jazz|classical|classica|chamber|orchestral|folk|acoustic|acustic|singer.songwriter|bossa nova)\b/,v:[2,4,3,4],reason:'O contexto acústico favorece a naturalidade dos timbres e a presença dos médios.'},
{re:/\b(hip.hop|rap|trap|dub|reggae)\b/,v:[4,3,2,2],reason:'Para este contexto rítmico, damos preferência à extensão dos graves e a agudos moderados.'},
{re:/\b(drum and bass|dubstep|edm|house|techno|trance|electro)\b/,v:[4,2,4,2],reason:'Como alternativa de escuta envolvente para música de dança, privilegiamos o impacto e a energia dos extremos.'},
{re:/\b(electronic|electronica|electronic[a-z]*|eletronic[a-z]*)\b/,v:[4,3,3,2],reason:'Para este contexto eletrónico, damos preferência à extensão dos graves sem perder clareza.'},
{re:/\b(metal|punk|hardcore|noise|industrial|shoegaze|grunge)\b/,v:[3,4,2,3],reason:'Nesta família musical, uma tonalidade controlada pode evitar acrescentar agressividade aos arranjos densos.'},
{re:/\b(funk|soul|r&b|rnb|rhythm and blues|disco)\b/,v:[4,4,2,2],reason:'Privilegiamos corpo rítmico e presença vocal.'},
{re:/\b(rock|pop|indie|alternative|alternativ[a-z]*|blues)\b/,v:[3,3,3,3],reason:'Uma apresentação versátil permite equilibrar vozes e instrumentação.'},
{re:/\b(ambient|post.rock|soundtrack|experimental)\b/,v:[3,3,3,5],reason:'Uma apresentação aberta pode ser interessante para explorar texturas e camadas.'}
];
function profile(a={},core={}){const genre=[a.genre,core.fields?.genre,...(Array.isArray(core.listenbrainz?.tags)?core.listenbrainz.tags:[])].filter(x=>typeof x==='string').join(' · ');const g=normalize(genre);const matched=rules.filter(x=>x.re.test(g));const target=matched.length?Array.from({length:4},(_,i)=>matched.reduce((s,x)=>s+x.v[i],0)/matched.length):[2,4,3,3];const reasons=matched.slice(0,2).map(x=>x.reason);const evidence=[];
// Only use explicitly sourced album context/comment. No synthetic genre-only acoustic claims.
const texts=[[a.album_context,a.context_source],[a.comment,a.comment_source]].filter(([t,u])=>typeof t==='string'&&urlOK(u)&&!/(guia de escuta em preparacao|sem descricao)/.test(normalize(t)));
const text=normalize(texts.map(x=>x[0]).join(' '));const cues=[[/\b(vozes|vocal|vocais|voice|vocals|voz)\b/,1,4,'presença vocal'],[/\b(sub.graves|sub.bass|bassline|linha de baixo|graves profundos)\b/,0,4,'graves'],[/\b(sibilancia|sibilance|harsh|agudos agressivos|bright|brilhante|abrasive|abrasiv[oa])\b/,2,2,'brilho ou agressividade'],[/\b(espacial|soundstage|espacialidade|spacious|ambiencia|reverberacao)\b/,3,4,'texturas espaciais']];
for(const [re,i,n,label] of cues)if(re.test(text)){target[i]=n;evidence.push(label)}
return {genre,target,reasons,evidence,refs:evidence.length?[...new Set(texts.map(x=>x[1]))]:[],fallback:!matched.length&&!evidence.length};}
function pick(p,type,pool){const weights=type==='iem'?[.3,.4,.3,0]:[.27,.33,.23,.17];return pool.filter(g=>g.type===type&&Array.isArray(g.v)&&g.v.length===4).map(g=>({g,cost:g.v.reduce((s,x,i)=>s+weights[i]*(x-p.target[i])**2,0)})).sort((a,b)=>a.cost-b.cost||a.g.id.localeCompare(b.g.id))[0]?.g??null;}
function recommend(a,core={},ids=[]){const p=profile(a,core);const owned=new Set(ids);const pool=catalog.filter(g=>owned.has(g.id));const iem=pick(p,'iem',pool),headphone=pick(p,'headphone',pool);const signature=iem&&headphone&&iem.signature!==headphone.signature?'mixed':(iem||headphone)?.signature??null;return {profile:p,iem,headphone,signature,pending:pool.filter(g=>!g.v).length};}
const api={gear,catalog,signatures,profile,recommend};if(typeof module!=='undefined'&&module.exports)module.exports=api;else root.NeedleAudiophile=api;
})(typeof window!=='undefined'?window:globalThis);
