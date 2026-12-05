"""Símbolos de cada ciudad: dibujos grandes (unos 130x100) propios, centrados en (0,0) = base del dibujo."""

S = {
 "portada": ('<path d="M-70 0c10-6 130-6 140 0v10h-140z" fill="#3E8EC4"/>'
             '<path d="M-48 2c-6-30-2-58 10-74 10-12 32-14 46-6 16 9 24 30 24 50 0 14-2 24-4 30h-20c4-14 4-34-4-46-8-12-24-12-32 0-8 13-8 32-4 46z" fill="#B98A5A"/>'
             '<path d="M-38-60c8-10 24-12 36-6M-44-30c2-10 6-18 12-24M18-46c6 10 8 24 6 40" stroke="#8C6440" stroke-width="2.4" fill="none"/>'
             '<path d="M-48 2c-6-30-2-58 10-74" stroke="#F3E3C5" stroke-width="2" fill="none"/>'
             '<path d="M-64 6c8-3 16-3 24 0s16 3 24 0M10 6c8-3 16-3 24 0s16 3 24 0" stroke="#BFE3F7" stroke-width="2" fill="none"/>'
             '<path d="M28-62q6-6 12 0q6-6 12 0" stroke="#2B3A4E" stroke-width="1.6" fill="none"/>'),
 "huascar": ('<path d="M-80 2c30 6 130 6 160 0v8h-160z" fill="#3E8EC4" opacity=".8"/><path d="M-72-14h138l-10 16h-122z" fill="#2B3440"/><path d="M-70-6h130l-4 6h-122z" fill="#B5543A"/><path d="M-40-14v-10h50v10z" fill="#3A4452"/><rect x="-24" y="-38" width="30" height="16" rx="7" fill="#4A5563"/><path d="M6-31h30" stroke="#2B3440" stroke-width="5" stroke-linecap="round"/><path d="M24-24v-12h10v12z" fill="#2B3440"/><path d="M-52-24V-78M38-24V-70" stroke="#5B4636" stroke-width="3"/><path d="M-66-60h28M26-58h24" stroke="#5B4636" stroke-width="2"/><g transform="translate(-52 -78)"><path d="M0 0h20v12H0z" fill="#D52B1E"/><path d="M0 0h20v6H0z" fill="#FFF"/><path d="M0 0h7v6H0z" fill="#0039A6"/><circle cx="3.5" cy="3" r="1.4" fill="#FFF"/></g><path d="M-10-44c4-10 14-12 18-6" stroke="#C9C2B4" stroke-width="3" fill="none" opacity=".7"/>'),
 "fuerte_niebla": ('<path d="M-70 0c20-10 120-10 140 0v10h-140z" fill="#3E8EC4"/><path d="M-66 0l10-22h120l6 22z" fill="#7BB661"/>'
             '<path d="M-52-22v-34h8v6h8v-6h8v6h8v-6h8v6h8v-6h8v6h8v-6h8v34z" fill="#A9A08F" stroke="#6E655A" stroke-width="1.4"/>'
             '<path d="M-52-40h104" stroke="#8C8375" stroke-width="1"/><path d="M-6-22v-14a6 6 0 0 1 12 0v14z" fill="#5B4636"/>'
             + "".join(f'<g transform="translate({x} -44)"><rect x="-1" y="-3" width="16" height="6" rx="3" fill="#2B2420"/><circle cx="3" cy="4" r="4" fill="#5B4636"/></g>' for x in (-48, -24, 20)) +
             '<path d="M0-56v-24" stroke="#5B4636" stroke-width="2"/><path d="M0-80h18v5H0z" fill="#FFF"/><path d="M0-75h18v5H0z" fill="#D52B1E"/><path d="M0-80h6v5H0z" fill="#0039A6"/>'),
 "torres_paine": ('<path d="M-70 0h140v8h-140z" fill="#5E9B4A"/><path d="M-66 0l20-44 14 10 10-30 8 6 6-22 8 2 6-26 8 8 4 18 10-6 10 28 12 18 16 38z" fill="#8F96A3"/>'
             '<path d="M-26-78l6-22 8 2 6-26 8 8 4 18 10-6-4 26h-34z" fill="#B7BEC9"/><path d="M-20-100l-2 10h8zM-6-124l-2 14h10zM10-102l-1 8h6z" fill="#FFF"/>'
             '<path d="M-66 0c20-6 30-8 40-14 16 6 30 4 46 0 16 6 30 10 46 14z" fill="#3E8E5A"/><path d="M-40 2c12-4 22-4 34 0" stroke="#5FA8D3" stroke-width="3" fill="none"/>'),
 "morro_arica": ('<path d="M-70 0c10-4 20-4 30 0v8h-30z" fill="#3E8EC4"/><path d="M-60 0c4-30 20-60 48-66 22 2 50 26 76 66z" fill="#A6784C"/>'
             '<path d="M-48-14c10-22 22-40 36-48M-10-60c12 6 26 18 38 34" stroke="#8A6038" stroke-width="2" fill="none"/>'
             '<path d="M-12-64v-34" stroke="#3A2A1E" stroke-width="2"/><path d="M-12-98h26v7h-26z" fill="#FFF"/><path d="M-12-91h26v7h-26z" fill="#D52B1E"/><path d="M-12-98h9v7h-9z" fill="#0039A6"/><circle cx="-7.5" cy="-94.5" r="1.6" fill="#FFF"/>'),
 "torre_reloj_iquique": ('<path d="M-30 0h60v6h-60z" fill="#C8B98F"/><path d="M-16 0v-60h32V0z" fill="#FFF" stroke="#6E655A" stroke-width="1.4"/><path d="M-20-60h40l-4-10h-32z" fill="#E8E2D4" stroke="#6E655A" stroke-width="1.2"/>'
             '<path d="M-12-70v-20h24v20z" fill="#FFF" stroke="#6E655A" stroke-width="1.2"/><circle cy="-80" r="7.5" fill="#FFF" stroke="#0B1F3A" stroke-width="1.6"/><path d="M0-80v-5M0-80l4 2" stroke="#0B1F3A" stroke-width="1.4"/>'
             '<path d="M-14-90l14-16 14 16z" fill="#7A2E2A"/><path d="M0-106v-8" stroke="#0B1F3A" stroke-width="1.4"/>'
             '<path d="M-10-50h8v14h-8zM2-50h8v14H2zM-10-28h8v14h-8zM2-28h8v14H2z" fill="#9FD3F2" stroke="#6E655A" stroke-width=".8"/>'),
 "faro_serena": ('<path d="M-70 4c20-4 120-4 140 0v6h-140z" fill="#F1DCA7"/><path d="M-70 6c20-3 40-3 60 0" stroke="#3E8EC4" stroke-width="4"/>'
             '<path d="M-22 4v-22h44v22z" fill="#F4EFE3" stroke="#8A8270" stroke-width="1.2"/><path d="M-12-18l3-56h18l3 56z" fill="#FFF" stroke="#8A8270" stroke-width="1.2"/>'
             '<path d="M-16-74h32v-6h-32z" fill="#F4EFE3" stroke="#8A8270" stroke-width="1.2"/><path d="M-16-80v-4h4v4M-6-80v-4h4v4M4-80v-4h4v4M12-80v-4h4v4" fill="#F4EFE3" stroke="#8A8270"/>'
             '<path d="M-7-84v-12h14v12z" fill="#F6B93B" stroke="#0B1F3A" stroke-width="1"/><path d="M-9-96l9-8 9 8z" fill="#0B1F3A"/>'
             '<path d="M-30-92l20 4M30-92l-20 4M-28-82l18 0M28-82l-18 0" stroke="#F6B93B" stroke-width="2.2"/>'),
 "reloj_flores": ('<ellipse cy="-14" rx="62" ry="24" fill="#5E9B4A"/><ellipse cy="-16" rx="54" ry="19" fill="#7BB661"/>'
             + "".join(f'<circle cx="{54 * __import__("math").cos(k * 0.5236):.1f}" cy="{-16 + 19 * __import__("math").sin(k * 0.5236):.1f}" r="4" fill="{c}"/>' for k, c in enumerate(["#E4572E", "#F6B93B", "#C76FD1", "#FFF"] * 3)) +
             '<path d="M0-16l-26-8M0-16l16-12" stroke="#0B1F3A" stroke-width="3.4" stroke-linecap="round"/><circle cy="-16" r="3.4" fill="#0B1F3A"/>'
             '<path d="M-40-20h6M34-20h6M-3-32h6M-3 0h6" stroke="#FFF" stroke-width="2.4"/>'),
 "medialuna": ('<ellipse cy="-14" rx="64" ry="26" fill="#A0785A"/><ellipse cy="-16" rx="52" ry="18" fill="#D9BE8C"/><path d="M-52-16c10 14 94 14 104 0" stroke="#7A5A3C" stroke-width="3" fill="none"/>'
             + "".join(f'<path d="M{x}-34v-14" stroke="#6B4A2E" stroke-width="2"/>' for x in (-50, -30, -10, 10, 30, 50)) +
             '<path d="M-50-48h100" stroke="#6B4A2E" stroke-width="2"/><g transform="translate(-6 -30)"><ellipse rx="10" ry="5" fill="#5B3E26"/><path d="M8-2l6-6 4 2-4 6z" fill="#5B3E26"/><path d="M-2-5v-8" stroke="#111" stroke-width="2.4"/><circle cx="-2" cy="-15" r="3" fill="#F2C9A0"/><path d="M-8-17h12l-2-3h-8z" fill="#2B2420"/></g>'),
 "iglesia_castro": ('<path d="M-60 0h120v6h-120z" fill="#7BB661"/><path d="M-44 0v-48h88V0z" fill="#F6C945" stroke="#6B4A2E" stroke-width="1.4"/><path d="M-50-48l50-26 50 26z" fill="#8E5EA2"/>'
             '<path d="M-38 0v-36h16V0zM22 0v-36h16V0z" fill="#8E5EA2" opacity=".85"/><path d="M-8 0v-26a8 8 0 0 1 16 0V0z" fill="#6B4A2E"/>'
             '<path d="M-44-48v-34h20v34M24-48v-34h20v34" fill="#F6C945" stroke="#6B4A2E" stroke-width="1.4"/><path d="M-48-82l14-24 14 24zM20-82l14-24 14 24z" fill="#8E5EA2"/>'
             '<path d="M-34-106v-8M34-106v-8M-37-110h6M31-110h6" stroke="#B8892B" stroke-width="1.6"/><circle cx="-34" cy="-66" r="4" fill="#FFF"/><circle cx="34" cy="-66" r="4" fill="#FFF"/>'),
 "osorno": ('<path d="M-72 0l52-70h40l52 70z" fill="#7A5C40"/><path d="M-20-70h40l18 24c-10 6-16-4-24 2s-14-6-22 2c-6-6-12 2-18-4-6 4-10-2-12-2z" fill="#FFF"/>'
             '<path d="M-72 0c30-8 110-8 144 0v8h-144z" fill="#3E8EC4"/><path d="M-60 4q8-4 16 0t16 0M20 4q8-4 16 0t16 0" stroke="#BFE3F7" stroke-width="1.6" fill="none"/>'),
 "villarrica": ('<path d="M-72 0l52-62h40l52 62z" fill="#6E5440"/><path d="M-20-62h40l16 22c-10 5-15-3-22 2s-13-5-20 2c-6-5-11 1-16-4-6 3-9-2-11-2z" fill="#FFF"/>'
             '<g class="es-humo"><circle cx="0" cy="-72" r="9" fill="#DADFE6"/><circle cx="12" cy="-88" r="12" fill="#E6E9EE"/><circle cx="28" cy="-104" r="14" fill="#EEF0F3"/></g><path d="M-6-62l6-4 6 4" stroke="#E4572E" stroke-width="2.4" fill="none"/>'),
 "san_cristobal": ('<path d="M-74 0C-52-40-22-58 0-60 24-58 54-40 74 0z" fill="#7BB661"/><path d="M-44-18c10-14 24-24 34-26M10-46c14 4 26 14 34 26" stroke="#5E9B4A" stroke-width="2" fill="none"/>'
             '<circle cx="0" cy="-104" r="30" fill="#FFF3C4" opacity=".55"/><path d="M-12-58h24l-4-10h-16z" fill="#E8E2D4" stroke="#B7AFA3"/>'
             '<path d="M-8-68c-3-20 0-34 8-40 8 6 11 20 8 40z" fill="#FFF" stroke="#9A9285" stroke-width="1.2"/>'
             '<path d="M-6-96l-16-10M6-96l16-10" stroke="#FFF" stroke-width="5" stroke-linecap="round"/><path d="M-6-96l-16-10M6-96l16-10" stroke="#9A9285" stroke-width="1" stroke-linecap="round" fill="none"/>'
             '<circle cx="0" cy="-114" r="6" fill="#FFF" stroke="#9A9285" stroke-width="1.2"/><circle cx="0" cy="-114" r="11" fill="none" stroke="#F6B93B" stroke-width="2"/>'
             '<path d="M34-26l20-22" stroke="#3A2A1E" stroke-width="1.4"/><path d="M42-38h10v8h-10z" fill="#D52B1E"/>'),
 "moai_grande": ('<path d="M-60 0h120v8h-120z" fill="#7BB661"/><path d="M-50-6h100v6h-100z" fill="#A89F93"/>'
             '<path d="M-24-6v-62c0-22 10-34 24-34s24 12 24 34v18l-8 10v34z" fill="#7D756C"/><path d="M-18-70h34" stroke="#4F4A44" stroke-width="5"/>'
             '<path d="M10-66v24" stroke="#4F4A44" stroke-width="3.4"/><path d="M-8-30h20" stroke="#4F4A44" stroke-width="3.4"/><path d="M-20-104h40v-12h-40z" fill="#B5543A"/>'),
 "valle_luna": ('<path d="M-72 0c10-20 26-30 40-26 8-20 30-30 44-14 10-14 30-12 40 10 8 2 14 18 20 30z" fill="#D98E5C"/>'
             '<path d="M-60-8c10-8 20-10 30-6M-20-30c8-6 18-6 26 0M20-24c8-6 16-4 22 4" stroke="#F3C6A0" stroke-width="2" fill="none"/>'
             '<path d="M18-14l4-26 4 4 2 22z" fill="#B76E44"/><path d="M30-14l3-18 3 4 1 14z" fill="#B76E44"/><circle cx="-40" cy="-60" r="10" fill="#F6E7B5"/><circle cx="-36" cy="-63" r="10" fill="#F7E7C6"/>'),
 "catedral_chillan": ('<path d="M-60 0h120v6h-120z" fill="#B7AFA3"/>' + "".join(f'<path d="M{-50 + k * 20} 0Q{-40 + k * 20} -{90 - abs(k - 2) * 12} {-30 + k * 20} 0" fill="none" stroke="#E8E2D4" stroke-width="8"/>' for k in range(5)) +
             '<path d="M-50 0Q-40-78-30 0M30 0Q40-78 50 0" fill="none" stroke="#CFC8BD" stroke-width="2"/><path d="M0-94v-14M-5-102h10" stroke="#8A7350" stroke-width="2.4"/>'),
 "angelmo": ('<path d="M-70 0c20-6 120-6 140 0v10h-140z" fill="#3E8EC4"/>' + "".join(f'<g transform="translate({x} -2)"><path d="M-14 0h28l-4 7h-20z" fill="{c}"/><path d="M0 0v-16" stroke="#5B4636" stroke-width="1.4"/></g>' for x, c in ((-46, "#E4572E"), (-14, "#F6B93B"), (18, "#3E8E5A"), (48, "#8E5EA2"))) +
             '<path d="M-60-30h120v24h-120z" fill="#FFF8EC" stroke="#8A7350" stroke-width="1"/><path d="M-62-30l6-10h112l6 10z" fill="#D52B1E"/><path d="M-50-40l-2 10h10l2-10zM-26-40l-2 10h10l2-10zM-2-40l-2 10h10l2-10zM22-40l-2 10h10l2-10zM46-40l-2 10h10l2-10z" fill="#FFF"/>'),
 "arco_udec": ('<path d="M-60 0h120v6h-120z" fill="#7BB661"/><path d="M-44 0v-50c0-20 20-34 44-34s44 14 44 34V0h-16v-46c0-12-12-22-28-22s-28 10-28 22V0z" fill="#E8E2D4" stroke="#8A8270" stroke-width="1.4"/>'
             '<path d="M-40-60c8-12 22-18 40-18" stroke="#B8892B" stroke-width="2" fill="none"/>'),
 "nielol": ('<path d="M-70 0C-50-46-16-66 6-64c24 2 50 26 64 64z" fill="#3E8E5A"/>' + "".join(f'<path d="M{x} {y}l6 12h-12z" fill="#2F6B3E"/>' for x, y in ((-40, -26), (-20, -46), (0, -54), (22, -44), (44, -22))) +
             '<g transform="translate(10 -64)"><path d="M0 0c6-2 10 2 10 8" stroke="#3E8E5A" stroke-width="1.6" fill="none"/><path d="M8 8l-4 4 2 9 4-1 4 1 2-9-4-4z" fill="#D52B1E"/></g>'),
 "fuerte_bulnes": ('<path d="M-70 0c20-6 120-6 140 0v10h-140z" fill="#3E8EC4"/><path d="M-66 0l8-14h116l8 14z" fill="#9CB58A"/>'
             + "".join(f'<path d="M{x}-14v-34" stroke="#7A5A3C" stroke-width="6"/>' for x in range(-50, 52, 8)) +
             '<path d="M-52-48h104" stroke="#5B3E26" stroke-width="3"/><path d="M-20-48l20-18 20 18z" fill="#7A5A3C"/><path d="M0-66v-20" stroke="#3A2A1E" stroke-width="1.6"/><path d="M0-86h16v4.5H0z" fill="#FFF"/><path d="M0-81.5h16V-77H0z" fill="#D52B1E"/><path d="M0-86h5.5v4.5H0z" fill="#0039A6"/>'),
}

# ciudad: (clave del símbolo, nombre del lugar en mapas.json que representa)
SIMBOLO = {
 "Arica": ("morro_arica", "Morro de Arica"), "Iquique": ("torre_reloj_iquique", "Torre del Reloj"), "Antofagasta": ("portada", "La Portada"),
 "San Pedro de Atacama": ("valle_luna", "Valle de la Luna"), "La Serena": ("faro_serena", "Faro Monumental"),
 "Viña del Mar": ("reloj_flores", "Reloj de Flores"), "Santiago": ("san_cristobal", "Cerro San Cristóbal"), "Rancagua": ("medialuna", "Medialuna Monumental"),
 "Chillán": ("catedral_chillan", "Catedral de Chillán"), "Concepción": ("huascar", "Monitor Huáscar (Talcahuano)"),
 "Temuco": ("nielol", "Cerro Ñielol"), "Pucón": ("villarrica", "Volcán Villarrica"), "Valdivia": ("fuerte_niebla", "Castillo de Niebla"),
 "Puerto Montt": ("angelmo", "Angelmó"), "Puerto Varas": ("osorno", "Volcán Osorno"), "Castro": ("iglesia_castro", "Iglesia San Francisco"),
 "Punta Arenas": ("fuerte_bulnes", "Fuerte Bulnes"), "Puerto Natales": ("torres_paine", "Parque Nacional Torres del Paine"), "Hanga Roa": ("moai_grande", "Ahu Tongariki"),
}
