<template>
  <svg class="garden" viewBox="0 0 660 300" xmlns="http://www.w3.org/2000/svg" aria-hidden="true">
    <defs>
      <linearGradient id="sky" x2="0.5" y2="1">
        <stop stop-color="#d5ebe6" />
        <stop offset="1" stop-color="#fff3db" />
      </linearGradient>
      <linearGradient id="sun" x2="0.2" y2="1">
        <stop stop-color="#ffb578" />
        <stop offset="1" stop-color="#ffdb9a" />
      </linearGradient>
      <linearGradient id="sea" x2="0.3" y2="1">
        <stop stop-color="#85c1b2" />
        <stop offset="1" stop-color="#377e75" />
      </linearGradient>
      <linearGradient id="skin" x2="0.7" y2="0.5">
        <stop stop-color="#ffe7bf" />
        <stop offset="1" stop-color="#efa77b" />
      </linearGradient>
      <linearGradient id="hair" x2="0.2" y2="1">
        <stop stop-color="#154d4b" />
        <stop offset="1" stop-color="#28736b" />
      </linearGradient>
      <linearGradient id="fade">
        <stop stop-color="white" stop-opacity="0" />
        <stop offset=".39" stop-color="white" />
      </linearGradient>
      <mask id="mist"><rect height="300" width="660" fill="url(#fade)" /></mask>
      <filter id="noise">
        <feTurbulence baseFrequency=".73" numOctaves="3" stitchTiles="stitch" />
      </filter>
      <path id="leaf" d="M0 0Q-17-26 3-55Q19-22 0 0" />
      <g id="sprig">
        <path d="M0 0Q-3-65 20-131" fill="none" stroke="currentColor" stroke-width="2" />
        <g fill="currentColor">
          <use href="#leaf" transform="translate(1 -18) rotate(-52) scale(.8 1.2)" />
          <use href="#leaf" transform="translate(2 -35) rotate(48) scale(1.2 1)" />
          <use href="#leaf" transform="translate(5 -56) rotate(-38) scale(1 1.2)" />
          <use href="#leaf" transform="translate(9 -76) rotate(53) scale(1 .88)" />
          <use href="#leaf" transform="translate(14 -96) rotate(-23) scale(.72 .94)" />
          <use href="#leaf" transform="translate(19 -125) rotate(23) scale(.68 .82)" />
        </g>
      </g>
      <g id="flower">
        <path
          fill="currentColor"
          d="M0 0C-23-8-6-25 0-6C6-25 23-8 6-2C26-2 12 15 3 4C7 23-12 18-4 4C-24 14-20-6 0 0"
        />
        <circle r="3.5" fill="#f7ba69" />
      </g>
      <path id="gull" d="M0 0Q10-2 16 5Q21-6 33-8Q21-2 17 9Q11 3 0 0" />
    </defs>
    <g mask="url(#mist)">
      <path fill="url(#sky)" d="M0 0H660V300H0z" />
      <circle cx="306" cy="121" r="67" fill="url(#sun)" />
      <g fill="none" stroke="#fff8e7" opacity=".84">
        <circle cx="306" cy="121" r="78" />
        <circle cx="306" cy="121" r="87" stroke-dasharray="2 5" />
      </g>
      <path
        fill="#fffdf3"
        d="M95 118Q125 110 157 112C178 86 223 98 230 111Q272 108 293 118Z M518 55Q536 45 554 47C573 27 609 30 622 45L660 51Z"
      />
      <path fill="#bdd5bd" d="M0 212C82 174 178 128 239 143S348 166 423 128S578 136 660 98V300H0Z" />
      <path fill="#98cabb" d="M0 224Q102 212 211 182C332 143 404 161 514 145L660 96V300H0Z" />
      <path fill="#d7e6d4" d="M0 186H494V300H0Z" />
      <path
        fill="#fff6d3"
        d="M277 187h56l-34 5 42 2-18 5-55 2 38-5-31-3 12-3ZM268 206h44l-17 4h-43zM279 214h51l-14 3h-40Z"
      />
      <path
        fill="url(#sea)"
        d="M0 185C153 120 172 175 287 185L159 195C239 204 350 226 432 198Q482 150 660 112V300H0Z"
      />
      <path fill="#41877c" d="M0 281Q140 194 238 234C317 261 394 199 441 192S542 181 660 135V300H0Z" />
      <g fill="#285c55">
        <use href="#gull" transform="translate(155 68) scale(.7)" />
        <use href="#gull" transform="translate(185 49) rotate(12) scale(.96)" />
        <use href="#gull" transform="translate(220 76) scale(.47)" />
      </g>
      <use href="#sprig" color="#529787" transform="translate(530 238) rotate(23) scale(1.24)" />
      <use href="#sprig" color="#83b196" transform="translate(631 224) rotate(-18) scale(.92)" />
      <path
        fill="url(#hair)"
        d="M401 99C404 17 521 11 540 87C560 164 596 130 633 161Q661 182 684 161V320H412L457 159Z"
      />
      <path
        fill="url(#skin)"
        d="M461 55C415 42 399 87 396 98Q392 108 397 117Q397 124 381 141Q377 146 392 149L390 156L397 160L392 164Q399 169 398 177C397 191 413 185 430 181C441 193 433 213 409 225L458 268L516 216C471 202 469 166 487 119Z"
      />
      <path fill="#d98767" d="M430 181Q452 174 463 151Q459 183 434 197Z" />
      <path fill="#a94f39" d="M390 156Q396 153 405 158L397 160ZM392 164L405 158Q402 166 392 164" />
      <path
        fill="#703d30"
        d="M401 116Q411 121 422 111Q418 124 398 117L395 112Z M401 105Q413 96 427 104Q413 101 401 107Z"
      />
      <ellipse cx="421" cy="137" rx="12" ry="7" fill="#ef916d" opacity=".35" />
      <path
        fill="url(#hair)"
        d="M388 100C396 63 417 40 457 39Q540 25 547 111C558 183 593 182 660 203V300H508C517 264 453 236 457 189Q457 158 478 134C449 135 443 102 449 79Q421 98 388 100Z"
      />
      <path fill="#fbb78a" d="M452 135C466 111 481 131 467 146Q458 155 453 148Z" />
      <path d="M458 140Q467 124 467 138" fill="none" stroke="#c97f61" stroke-width="2" />
      <circle cx="458" cy="150" r="4" fill="#fff4cf" />
      <path fill="#ed985e" d="M321 300C333 266 364 245 401 229L429 208Q449 228 488 224L572 300Z" />
      <path fill="#ffd196" d="M347 300Q361 246 431 212L428 206Q350 241 329 300Z" />
      <path
        fill="#185651"
        d="M460 174C446 254 502 236 552 243C611 249 632 222 677 216V300H431C464 245 427 229 460 174Z"
      />
      <g fill="none" stroke="#8fbe97" opacity=".53" stroke-width="1.2">
        <path d="M437 60C507 12 538 110 507 146S472 236 562 229S657 202 693 231" />
        <path d="M479 49Q535 53 537 128Q538 184 593 174T680 197" />
        <path
          d="M463 168C438 245 490 258 575 249T682 270M409 81Q468 27 497 80T478 177Q466 227 540 214T662 193"
        />
      </g>
      <use href="#sprig" color="#aed09e" transform="translate(574 309) rotate(16) scale(1.07)" />
      <use href="#sprig" color="#86bba4" transform="translate(598 303) rotate(-44) scale(.88)" />
      <use href="#sprig" color="#f9ce86" transform="translate(541 316) rotate(-26) scale(.61)" />
      <use href="#flower" color="#fff5d8" transform="translate(557 226) rotate(-12) scale(1.28)" />
      <use href="#flower" color="#f4a570" transform="translate(610 195) scale(.8)" />
      <use href="#flower" color="#ffefd1" transform="translate(514 249) scale(.62)" />
      <use href="#sprig" color="#164f4e" transform="translate(632 355) rotate(2) scale(.97)" />
      <path fill="#29695e" d="M0 282Q183 227 342 300H0Z" />
      <use href="#sprig" color="#34776a" transform="translate(237 330) rotate(-42) scale(.86)" />
      <use href="#sprig" color="#185956" transform="translate(252 329) rotate(18) scale(.72)" />
      <use href="#flower" color="#ffd187" transform="translate(275 234) scale(.67)" />
      <use href="#flower" color="#fff7e5" transform="translate(225 262) scale(.9)" />
      <rect
        width="660"
        height="300"
        filter="url(#noise)"
        opacity=".22"
        style="mix-blend-mode: multiply"
      />
    </g>
  </svg>
</template>
