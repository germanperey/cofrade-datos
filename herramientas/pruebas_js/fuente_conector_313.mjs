import fs from 'fs';
const s = fs.readFileSync('sitio/modulos/voz.js','utf8');
const a = s.indexOf('var nSegun = 0;'), b = s.indexOf('function tx(', a);
const parenLine = s.split('\n').find(l => l.includes('regla 313: «(La Tercera).»'));
const code = `var TXes={segun:['Según {f}.','Lo informa {f}.','Lo publica {f}.'],segunU:['según {f}','de acuerdo con {f}','según informa {f}']};
function tx(k){return TXes[k]} var document={querySelectorAll:()=>[{textContent:'La Tercera'},{textContent:'+ Atacama Noticias, BioBioChile'}]};
${s.slice(a,b)} function norm(t){
${parenLine}
return t; }
return {unirFuente, norm, esMedio};`;
const f = new Function(code)();
console.log(f.unirFuente('Llegó el primer astronauta a la Luna.', 'La Tercera'));
console.log(f.unirFuente('¿Quién ganó la elección?', 'Emol'));
console.log(f.norm('Explosiones en Serbia dejan 11 muertos (El País).'));
console.log(f.norm('Un sistema frontal deja 30.000 clientes sin luz (La Tercera). Otra cosa.'));
console.log(f.norm('El IPC subió (INE).'));
console.log(f.norm('Se juega la final (Chile).'));
console.log(f.norm('Alza en (dólares) hoy.'));
console.log(f.norm('Reportan nevazón (Atacama Noticias, BioBioChile).'));
const ok = /^Llegó el primer astronauta a la Luna, (según|de acuerdo con|según informa) La Tercera\.$/.test(f.unirFuente('Llegó el primer astronauta a la Luna.', 'La Tercera'))
  && /, (según|de acuerdo con|según informa) El País\./.test(f.norm('Explosiones en Serbia dejan 11 muertos (El País).')) && f.unirFuente('Uno pasó.', 'X') === f.unirFuente('Uno pasó.', 'X') && f.norm('El IPC subió (INE).') === 'El IPC subió (INE).'
  && f.norm('Se juega la final (Chile).') === 'Se juega la final (Chile).' && /segunU/.test(s) && (s.match(/"segunU"/g) || []).length === 3;
console.log(ok ? 'OK 313' : 'MAL 313');
