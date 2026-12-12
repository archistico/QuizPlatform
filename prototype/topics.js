const TOPICS = [
  {
    "id": 6,
    "area": 1,
    "title": "Pensi di conoscere la grammatica italiana?",
    "count": 20,
    "first": 1,
    "last": 20
  },
  {
    "id": 7,
    "area": 1,
    "title": "Grammatica e lingua italiana: qual è il tuo grado di conoscenza?",
    "count": 10,
    "first": 21,
    "last": 30
  },
  {
    "id": 8,
    "area": 1,
    "title": "Conosci i verbi della lingua italiana?",
    "count": 10,
    "first": 31,
    "last": 40
  },
  {
    "id": 9,
    "area": 1,
    "title": "Sai coniugare correttamente i verbi?",
    "count": 20,
    "first": 41,
    "last": 60
  },
  {
    "id": 10,
    "area": 1,
    "title": "Sai coniugare i verbi al passato?",
    "count": 10,
    "first": 61,
    "last": 70
  },
  {
    "id": 11,
    "area": 1,
    "title": "Sai utilizzare correttamente il congiuntivo?",
    "count": 20,
    "first": 71,
    "last": 90
  },
  {
    "id": 12,
    "area": 1,
    "title": "Conosci l’uso dei verbi riflessivi?",
    "count": 10,
    "first": 91,
    "last": 100
  },
  {
    "id": 13,
    "area": 1,
    "title": "Sai utilizzare correttamente gli avverbi?",
    "count": 10,
    "first": 101,
    "last": 110
  },
  {
    "id": 14,
    "area": 1,
    "title": "Conosci l’uso degli aggettivi?",
    "count": 10,
    "first": 111,
    "last": 120
  },
  {
    "id": 15,
    "area": 1,
    "title": "Quanto conosci gli aggettivi determinativi?",
    "count": 10,
    "first": 121,
    "last": 130
  },
  {
    "id": 16,
    "area": 1,
    "title": "Quanto conosci i pronomi?",
    "count": 10,
    "first": 131,
    "last": 140
  },
  {
    "id": 17,
    "area": 1,
    "title": "Conosci l’uso corretto dell’apostrofo?",
    "count": 10,
    "first": 141,
    "last": 150
  },
  {
    "id": 18,
    "area": 1,
    "title": "Ricordi l’uso corretto dell’accento?",
    "count": 20,
    "first": 151,
    "last": 170
  },
  {
    "id": 19,
    "area": 1,
    "title": "Sai fare l’analisi del periodo?",
    "count": 10,
    "first": 171,
    "last": 180
  },
  {
    "id": 20,
    "area": 1,
    "title": "Come te la cavi con la sintassi del periodo?",
    "count": 10,
    "first": 181,
    "last": 190
  },
  {
    "id": 22,
    "area": 2,
    "title": "Quanto conosci la lingua italiana?",
    "count": 30,
    "first": 191,
    "last": 220
  },
  {
    "id": 23,
    "area": 2,
    "title": "Conosci i dialetti della lingua italiana?",
    "count": 10,
    "first": 221,
    "last": 230
  },
  {
    "id": 24,
    "area": 2,
    "title": "Conosci i modi di dire italiani?",
    "count": 10,
    "first": 231,
    "last": 240
  },
  {
    "id": 25,
    "area": 2,
    "title": "Sai risalire all’etimologia delle parole?",
    "count": 20,
    "first": 241,
    "last": 260
  },
  {
    "id": 26,
    "area": 2,
    "title": "Conosci l’origine delle parole della lingua italiana?",
    "count": 10,
    "first": 261,
    "last": 270
  },
  {
    "id": 27,
    "area": 2,
    "title": "Conosci la corretta ortografia di queste parole?",
    "count": 10,
    "first": 271,
    "last": 280
  },
  {
    "id": 28,
    "area": 2,
    "title": "Quanto conosci le figure retoriche della lingua italiana?",
    "count": 10,
    "first": 281,
    "last": 290
  },
  {
    "id": 29,
    "area": 2,
    "title": "Conosci i neologismi e i forestierismi della lingua italiana?",
    "count": 10,
    "first": 291,
    "last": 300
  },
  {
    "id": 30,
    "area": 2,
    "title": "Conosci le parole difficili della lingua italiana?",
    "count": 10,
    "first": 301,
    "last": 310
  },
  {
    "id": 31,
    "area": 2,
    "title": "Conosci le parole poco usate della lingua italiana?",
    "count": 10,
    "first": 311,
    "last": 320
  },
  {
    "id": 32,
    "area": 2,
    "title": "Sai tradurre ogni parola latina in italiano?",
    "count": 10,
    "first": 321,
    "last": 330
  },
  {
    "id": 34,
    "area": 3,
    "title": "Conosci la storia della lingua italiana?",
    "count": 10,
    "first": 331,
    "last": 340
  },
  {
    "id": 35,
    "area": 3,
    "title": "Conosci i padri della letteratura italiana?",
    "count": 10,
    "first": 341,
    "last": 350
  },
  {
    "id": 36,
    "area": 3,
    "title": "Conosci Dante Alighieri?",
    "count": 10,
    "first": 351,
    "last": 360
  },
  {
    "id": 37,
    "area": 3,
    "title": "Quanto conosci Francesco Petrarca?",
    "count": 10,
    "first": 361,
    "last": 370
  },
  {
    "id": 38,
    "area": 3,
    "title": "Quanto conosci Alessandro Manzoni?",
    "count": 10,
    "first": 371,
    "last": 380
  },
  {
    "id": 39,
    "area": 3,
    "title": "Quante ne sai su Gianni Rodari?",
    "count": 10,
    "first": 381,
    "last": 390
  },
  {
    "id": 40,
    "area": 3,
    "title": "Quanto conosci Carlo Collodi?",
    "count": 10,
    "first": 391,
    "last": 400
  },
  {
    "id": 41,
    "area": 3,
    "title": "Quanto conosci la letteratura nel periodo del Barocco italiano?",
    "count": 10,
    "first": 401,
    "last": 410
  },
  {
    "id": 42,
    "area": 3,
    "title": "Quanto conosci la letteratura del secondo Novecento italiano?",
    "count": 10,
    "first": 411,
    "last": 420
  },
  {
    "id": 43,
    "area": 3,
    "title": "Quanto conosci Le ultime lettere di Jacopo Ortis di Ugo Foscolo?",
    "count": 10,
    "first": 421,
    "last": 430
  },
  {
    "id": 44,
    "area": 3,
    "title": "Conosci gli autori italiani contemporanei?",
    "count": 10,
    "first": 431,
    "last": 440
  },
  {
    "id": 45,
    "area": 3,
    "title": "Quanto conosci la poesia italiana?",
    "count": 11,
    "first": 441,
    "last": 451
  },
  {
    "id": 46,
    "area": 3,
    "title": "Riesci a indovinare di che poesia si tratta attraverso alcuni indizi?",
    "count": 10,
    "first": 452,
    "last": 461
  },
  {
    "id": 47,
    "area": 3,
    "title": "Riesci a completare il titolo della poesia con la parola mancante?",
    "count": 10,
    "first": 462,
    "last": 471
  },
  {
    "id": 48,
    "area": 3,
    "title": "Riesci a indovinare di che poesia si tratta leggendo alcuni suoi versi?",
    "count": 10,
    "first": 472,
    "last": 481
  },
  {
    "id": 49,
    "area": 3,
    "title": "Sai riconoscere le poesie di Giacomo Leopardi da un verso?",
    "count": 10,
    "first": 482,
    "last": 491
  },
  {
    "id": 50,
    "area": 3,
    "title": "Sai riconoscere le poesie di Giovanni Pascoli dall’incipit?",
    "count": 10,
    "first": 492,
    "last": 501
  }
];
