'use strict';
(() => {
  // Teaching happens before a round. Nothing here starts a timer or records a score.
  let lesson, step, picked, solved, cursor;
  const repeat = (n, render) => Array.from({length:n}, (_, i) => render(i)).join('');
  const card = (title, badge, pages, drill) => ({title, badge, pages, drill});
  const show = (text, model, next='Next') => ({text, model, next});
  const ask = (text, model, choices, answer, why, worked) => ({text, model, choices, answer, why, worked});
  const type = (text, target) => ({text, target});
  const eq = text => '<div class="ls-sum">'+text+'</div>';

  // Number models use both position and colour to distinguish the parts.
  function stars(blue, yellow=0, crossed=0, total=blue+yellow) {
    const n = blue + yellow;
    return '<div class="ls-stars" aria-hidden="true">'+repeat(total, i => {
      const tone = i >= n ? 'blank' : i >= blue ? 'gold' : 'blue';
      const gone = i < n && i >= n - crossed;
      return '<i class="'+tone+(gone?' gone':'')+'">'+icon('star',36)+'</i>';
    })+'</div>';
  }
  function line(here, there, labels=[0,1,2,3,4,5,6]) {
    return '<div class="ls-line">'+repeat(labels.length, i => '<b class="'+(i===here?'here':i===there?'there':'')+'">'+labels[i]+'</b>')+'</div>';
  }
  function bond(whole, a, b) {
    return '<div class="ls-bond"><b>'+whole+'</b><div><i>'+a+'</i><i>'+b+'</i></div></div>';
  }
  function bar(whole, a, b, width) {
    return '<div class="ls-bar"><b>'+whole+'</b><div><i style="width:'+width+'%">'+a+'</i><i>'+b+'</i></div></div>';
  }
  function rows(n, size, split) {
    return '<div class="ls-array" aria-hidden="true">'+repeat(n, r =>
      '<div class="'+(r < split ? 'blue' : 'gold')+'">'+repeat(size, () => '<i></i>')+'</div>')+'</div>';
  }
  function columns(h,t,o) {
    const parts = h === null ? [[t,'Tens'],[o,'Ones']] : [[h,'Hundreds'],[t,'Tens'],[o,'Ones']];
    return '<div class="ls-columns">'+parts.map(([n,label])=>'<div><span>'+label+'</span><b>'+n+'</b></div>').join('')+'</div>';
  }
  function division(n, quotient) {
    return '<div class="ls-div"><b>'+quotient+'</b><span>6</span><i>'+n+'</i></div>';
  }
  function tables(n) {
    const five = n * 5, two = n * 2;
    return card('Times '+n,'×'+n,[
      show('Seven rows. Each row has '+n+' dots. Count the top five rows first.', rows(7,n,5)+eq('5 × '+n+' = '+five),'Add the last two'),
      ask('Two more rows make '+two+'. How many dots are there in all?', rows(7,n,5)+eq(five+' + '+two+' = ?'),
        [6*n, 7*n, 8*n], 7*n, '7 × '+n+' = '+(7*n)+'. Five rows and two rows make seven.'),
    ], n<=5?12:n-1);
  }
  function longDivision(leftover) {
    const n=leftover?645:642, r=leftover?3:0;
    return card(leftover?'Remainders':'Long division',leftover?'R':'÷',[
      show('Start on the left. Six fits into six once. Write 1 above the 6.', division(n,'1··'),'Bring down 4'),
      show('Six cannot fit into four. Write 0 above the 4 to save the tens place.', division(n,'10·')+eq('4 < 6'),'Bring down '+n%10),
      ask('Now divide '+(42+r)+' by 6. Seven groups use 42. How many are left?', division(n,107)+eq((42+r)+' − 42 = ?'),
        [0,3,6], r, leftover?'107 R 3. The remainder is smaller than 6.':'642 ÷ 6 = 107. Nothing is left over.',
        workedSteps({prompt:n+' ÷ 6'},'107r'+r))
    ],leftover?11:10);
  }

  function mathBook() {
    const early = kid === 'bear';
    const starter = {
      count:card('Count the stars','123',[
        show('Point to one star at a time. Say the numbers aloud.', stars(3)+eq('1 · 2 · 3'),'Count more'),
        ask('How many stars do you see?', stars(4),[3,4,5],4,'Four stars! The last number tells how many.')
      ]),
      steps:card('One more, one less','+1',[
        show('Start at 3. Hop one space to the right to find one more.', line(3,4)+eq('3 + 1 = 4'),'Hop back'),
        ask('Start at 3 again. What is one less? Hop left.',line(3)+eq('3 − 1 = ?'),[2,3,4],2,'One step back from 3 is 2.')
      ]),
      compare:card('Big or small?','>',[
        show('Count the blue stars. Now count the gold stars.',stars(2)+stars(0,4),'Compare'),
        ask('Which group has more stars?', stars(2)+stars(0,4),[2,4],4,'Four is bigger than two.')
      ]),
      add:card('Put together','+',[
        show('Three blue stars. Two gold stars. Join the groups.',stars(3)+stars(0,2),'Join the stars'),
        ask('How many stars are there in all?',stars(3,2)+eq('3 + 2 = ?'),[4,5,6],5,'3 + 2 = 5. You put the two parts together!')
      ],1),
      take:card('Take away','−',[
        show('Start with five stars. Two fade away.',stars(5),'Take away two'),
        ask('Count the bright stars left.',stars(5,0,2)+eq('5 − 2 = ?'),[2,3,4],3,'5 − 2 = 3. Three stars are left.')
      ],2),
      zero:card('Meet zero','0',[
        show('Zero means none. Add no stars. You still have three.',stars(3)+eq('3 + 0 = 3')),
        ask('Now take away zero stars. How many are left?',stars(3)+eq('3 − 0 = ?'),[0,2,3],3,'Still three! Taking away zero leaves the same number.')
      ]),
      bonds:card('Number bonds','?',[
        show('Five is the whole. The parts are 3 and 2.',bond(5,3,2)+stars(3,2),'Find a part'),
        ask('The whole is still 5. One part is 4. What is the other part?',bond(5,4,'?')+stars(4,0,0,5),[1,2,3],1,'4 and 1 make 5.')
      ]),
      double:card('Doubles','×2',[
        show('A double means two groups with the same number.',stars(3)+stars(0,3)+eq('3 + 3 = 6')),
        ask('What is double 4?',stars(4)+stars(0,4)+eq('4 + 4 = ?'),[6,8,9],8,'4 + 4 = 8. Two equal groups!')
      ]),
      ten:card('Make ten','10',[
        show('Two full rows of five make ten.',stars(5,5),'Find the missing stars'),
        ask('Eight stars are here. How many more will fill the frame?',stars(8,0,0,10)+eq('8 + ? = 10'),[1,2,3],2,'Eight and two make ten.')
      ],1),
      teen:card('Ten and more','13',[
        show('See a full group of ten and three extra stars.',stars(10)+stars(0,3)+eq('10 + 3 = 13')),
        ask('Add the four gold stars to the ten.',stars(10)+stars(0,4)+eq('10 + 4 = ?'),[4,13,14],14,'14 is one ten and four ones.')
      ]),
      story:card('Story bars','▰',[
        show('Jo has 5 bells. She gives 2 away. The long bar shows all 5.',bar(5,2,'?',40),'Find the missing part'),
        ask('How many bells does Jo have left?',bar(5,2,'?',40)+eq('5 − 2 = ?'),[2,3,4],3,'2 + 3 = 5. Jo has 3 bells left.')
      ],2)
    };
    if(early) {
      // The numbered worksheet drills on these starter cards belong to Fox.
      Object.values(starter).forEach(item=>{item.drill=undefined;});
      return {...starter,...workbook.lessons()};
    }
    return {
      add:starter.add, take:starter.take, bonds:starter.bonds, double:starter.double, ten:starter.ten,
      bridge:card('Add across ten','+5',[
        show('Eight needs two more to make ten. Split 5 into 2 and 3.',bond(5,2,3)+eq('8 + 5'),'Move two stars'),
        ask('8 + 2 makes ten. Add the other three.',stars(8,2)+stars(0,3)+eq('10 + 3 = ?'),[11,12,13],13,'8 + 5 = 13. Make ten, then add what is left.')
      ],1),
      back:card('Subtract across ten','−5',[
        show('Take 5 from 13. First take away the 3 extra stars to get to 10.',stars(10)+stars(0,3,3)+eq('13 − 3 = 10'),'Take away two more'),
        ask('Three are gone. Take away the other two. How many are left?',stars(10,0,2)+eq('10 − 2 = ?'),[7,8,9],8,'13 − 5 = 8. Subtract 3, then 2.')
      ],2),
      story:card('Story bars','▰',[
        show('Anna has 45 beads. She gives away 18. The long bar is the whole.',bar(45,18,'?',40),'Find the missing part'),
        ask('18 is one part. How many beads does Anna keep?',bar(45,18,'?',40)+eq('45 − 18 = ?'),[23,27,33],27,'18 + 27 = 45. Anna keeps 27 beads.', workedSteps({prompt:'45 − 18'},27))
      ],3),
      place:card('Place value','100',[
        show('Read from left to right. Two hundreds, four tens and three ones.',columns(2,4,3)+eq('200 + 40 + 3 = 243')),
        ask('What is the value of the 4 in 243?',columns(2,4,3),[4,40,400],40,'Four tens are worth 40.')
      ],4),
      carry:card('Trade for a ten','+10',[
        show('Add 38 and 24. Add the ones first. Eight and four make twelve.',columns(null,5,12)+eq('30 + 20 + 12'),'Trade ten ones'),
        ask('Trade ten ones for a ten. How much do you have now?',columns(null,6,2)+eq('38 + 24 = ?'),[52,62,72],62,'Six tens and two ones make 62.',workedSteps({prompt:'38 + 24'},62))
      ],3),
      trade:card('Trade for ones','−8',[
        show('Solve 54 − 28. Four ones are too few to take away eight.',columns(null,5,4)+eq('54 − 28'),'Trade one ten'),
        show('Trade a ten for ten ones. The total stays 54.',columns(null,4,14)+eq('40 + 14 = 54'),'Now subtract'),
        ask('Take 8 from 14 and 2 tens from 4 tens. What is left?', columns(null,2,6)+eq('54 − 28 = ?'),[26,34,36],26,'Two tens and six ones make 26.', workedSteps({prompt:'54 − 28'},26))
      ],3),
      bigAdd:card('Add three digits','+++',[
        show('Add 246 and 178 by place. Start with 6 + 8 ones, then 4 + 7 tens and 2 + 1 hundreds.',columns(3,11,14)+eq('246 + 178'),'Trade ten ones'),
        show('Ten ones make a new ten. Now we have twelve tens.',columns(3,12,4),'Trade ten tens'),
        ask('Ten tens make a new hundred. What is the total?',columns(4,2,4)+eq('246 + 178 = ?'),[314,414,424],424,'424. Both trades kept the same total.',workedSteps({prompt:'246 + 178'},424))
      ],4),
      bigTake:card('Take three digits','−',[
        show('Solve 413 − 176. To take away 6 ones, trade your ten for ten ones.',columns(4,0,13)+eq('413 − 176'),'Trade a hundred'),
        show('We still need to take away 7 tens. Trade a hundred for ten tens.',columns(3,10,13),'Now subtract'),
        ask('Take away 6 ones, 7 tens and 1 hundred.',columns(3,10,13)+eq('413 − 176 = ?'),[237,247,337],237,'Two hundreds, three tens and seven ones.',workedSteps({prompt:'413 − 176'},237))
      ],4),
      zeros:card('Across zeroes','00',[
        show('For 300 − 46, first trade one hundred for ten tens.',columns(2,10,0)+eq('200 + 100 = 300'),'Trade one ten'),
        show('Now trade one ten for ten ones. You still have 300.',columns(2,9,10),'Take away 46'),
        ask('Subtract 6 ones and 4 tens. Keep both hundreds.',columns(2,5,4)+eq('300 − 46 = ?'),[254,264,354],254,'300 − 46 = 254. Check by adding 46 back.', workedSteps({prompt:'300 − 46'},254))
      ],4),
      times:tables(4), six:tables(6), seven:tables(7), eight:tables(8), nine:tables(9),
      product:card('Big products','×7',[
        show('Each of 24 boxes holds 7 bells. Split 24 into tens and ones.',bond(24,20,4)+eq('24 × 7')),
        show('Multiply each part by 7. Twenty groups give 140 bells. Four groups give 28.',bar('?',140,28,78)),
        ask('How many bells are in all 24 boxes?',eq('140 + 28 = ?'),[148,158,168],168,'24 × 7 = 168. Multiply the parts, then add.',workedSteps({prompt:'24 × 7'},168))
      ],9),
      divide:card('Equal groups','÷',[
        show('Split 18 dots into equal rows of 6.',rows(3,6,3)+eq('18 ÷ 6'),'Count the rows'),
        ask('How many groups of six are there?',rows(3,6,2)+eq('? × 6 = 18'),[2,3,4],3,'18 ÷ 6 = 3 because 3 × 6 = 18.')
      ],13),
      long:longDivision(false), remainder:longDivision(true)
    };
  }

  function typingBook() {
    const young = kid === 'bear';
    return {
      home:card('Home row','F J',[
        type('Feel the bumps on F and J. Tap F with your left pointer.', 'f'),
        type('Tap J with your right pointer. Let your fingers rest on the bumps.', 'j'),
        type('Take turns. Left pointer, then right pointer.', young?'fj':'fjfj')
      ],9),
      fingers:card('Finger teams','A L',[
        type('Rest your left fingers on A S D F. Tap from your pinky to your pointer.', 'asdf'),
        type('Rest your right fingers on J K L and the semicolon. Tap from your pointer to your pinky.', 'jkl;')
      ],1),
      reach:card('Reach and return','R V',[
        type('Reach up from F for R. Come home to F.', 'rf'),
        type('Reach down from F for V. Come home to F.', 'vf'),
        type('Try it with your right pointer. Up to U, home to J, down to M, home to J.', 'ujmj')
      ],1),
      number:card('Number row','123',[
        type('Reach up to the top row. Use your left pinky for 1.', '1'),
        type('Use your left ring finger for 2 and your middle finger for 3.', '23'),
        type('Find 7 with your right pointer and 8 with your middle finger.', '78')
      ],2),
      space:card('Space between words','␣',[
        type('Tap F, press the space bar once with your thumb, then tap J.', 'f j'),
        type('Leave one space between words.', young?'we go':'a blue star')
      ],6),
      shift:card('Capital letters','⇧',[
        type('Hold right Shift with your pinky. Tap A, then let go.', 'A'),
        type('Use left Shift for a letter on the right. Try J.', 'J'),
        type('Use Shift only for the first letter of your name.', names[kid])
      ],4),
      stops:card('Punctuation','?!',[
        type('Use your right ring finger to tap the period.', '.'),
        type('Hold left Shift and tap the slash key for a question mark.', '?'),
        type('Hold right Shift and tap 1 for an exclamation mark.', '!')
      ],3),
      edit:card('Editing keys','⌫',[
        {key:'ArrowLeft', word:'caxt', at:4, text:'Let’s fix the word cat. Press the left arrow to move the blue line before the t.'},
        {key:'Backspace', word:'caxt', at:3, text:'Erase the x to the left of the line. Press Backspace, called Delete on a Mac.'},
        {key:'ArrowRight', word:'cat', at:2, text:'Now it says cat! Press the right arrow to move past the t.'},
        {key:'Enter', word:'cat', at:3, text:'Press Enter or Return to start a new line.', why:'You fixed cat and started a new line!'}
      ],5),
      words:card('Steady typing','abc',[
        type('Settle your fingers on the home row. Read the word first.', young?'map':'quest'),
        type('Look one letter ahead. Take your time.', young?'star':'castle'),
        type('Tap a space between words. Keep a steady beat.', young?'we win':'get the key')
      ],5),
      sentence:card('A whole sentence','Aa',[
        type('Hold Shift for the first letter, then let go.', 'Go'),
        type('Add a space and one more word. End with a period.', 'Go up.'),
        type('Try it all together. Check the capital, spaces and ending.', young?'I can go.':'We found the key!')
      ],7)
    };
  }

  // The server supplies the topic with the level, so new demonstrations stay
  // attached to their practice set even when the player opens it as a replay.
  function tablePages(n) {
    if(n===0) return [
      show('Three empty baskets. Each has zero apples.',eq('0 + 0 + 0 = 0')),
      ask('What if six baskets are empty?',eq('6 × 0 = ?'),[0,1,6],0,'Any number of empty groups still gives zero.')
    ];
    const plans = [
      null,
      ['Four groups of one have four dots.', '1 + 1 + 1 + 1 = 4'],
      ['Pairs are doubles. Two in each of four rows means four plus four.', '4 + 4 = 8'],
      ['Count two columns, then add one column.', '8 + 4 = 12'],
      ['Double four, then double again.', '8 + 8 = 16'],
      ['Count by fives. The last digit goes back and forth between 5 and 0.', '5, 10, 15, 20'],
      ['Six is five and one. Count five dots per row, then one extra per row.', '20 + 4 = 24'],
      ['Seven is five and two. Start with five per row. Add two more per row.', '20 + 8 = 28'],
      ['Double four three times. Each double makes twice as many columns.', '4 → 8 → 16 → 32'],
      ['Nine is one less than ten. Take one away for each row of ten.', '40 − 4 = 36'],
      ['Each row is a ten. Four rows make four tens.', '10 + 10 + 10 + 10 = 40'],
      ['Split eleven into ten and one. Start with four tens. Add four ones.', '40 + 4 = 44'],
      ['A dozen is twelve. Count four tens, then four pairs.', '40 + 8 = 48']
    ];
    const [tip, example] = plans[n];
    return [
      show(tip,rows(4,n,4)+eq(example),'Add a row'),
      ask('Add one more row of '+n+'. How many dots now?',rows(5,n,4)+eq('5 × '+n+' = ?'),
        [4*n,5*n,6*n],5*n,'4 × '+n+' is '+4*n+'. Add '+n+' to get '+5*n+'.')
    ];
  }

  function divisionPages(n) {
    const total=4*n;
    return [
      show('Four rows of '+n+' make '+total+'. Turn the multiplication around to divide.',
        rows(4,n,4)+eq('4 × '+n+' = '+total)),
      ask('How many groups of '+n+' fit in '+total+'?',rows(4,n,4)+eq(total+' ÷ '+n+' = ?'),
        [3,4,5],4,'There are four groups. Multiply to check your answer.')
    ];
  }

  function mathPages(topic) {
    if(/^times\d+$/.test(topic)) return tablePages(Number(topic.slice(5)));
    if(/^divide\d+$/.test(topic)) return divisionPages(Number(topic.slice(6)));
    if(topic==='product' || topic==='long') return mathBook()[topic].pages;

    // Explanation, picture, quick check, answer choices and feedback.
    const examples = {
      groups:['A row is one group. Here are three equal groups of two.',rows(3,2,3),
        'Three rows, two in each. How many dots?',rows(3,2,3)+eq('3 × 2 = ?'),[3,5,6],6,'2 + 2 + 2 = 6. Three groups of two make six.'],
      repeat:['Each row adds three dots. Count them in jumps of three.',rows(3,3,3)+eq('3 + 3 + 3 = 9'),
        'Add one more row. How many now?',rows(4,3,3)+eq('3 + 3 + 3 + 3 = ?'),[10,12,15],12,'Four threes make twelve.'],
      rotate:['Four rows of three make twelve. Turn the array sideways.',rows(4,3,4)+eq('4 × 3 = 12'),
        'Now there are three rows. How many in each?',rows(3,4,3)+eq('3 × ? = 12'),[3,4,12],4,'4 × 3 and 3 × 4 both make twelve.'],
      skip:['Look at the gap. Each number is five more than the last.',eq('5, 10, 15, 20'),
        'Take one more jump of five.',eq('15, 20, ?'),[21,24,25],25,'20 + 5 = 25. Count the same amount each time.'],
      groupsStory:['Five pairs of mittens means five groups of two.',rows(5,2,5),
        'How many mittens in all?',eq('5 × 2 = ?'),[7,10,12],10,'Five pairs make ten mittens.'],
      share:['Share 12 shells equally among 3 children. Each child gets a row.',rows(3,4,3),
        'How many shells in each row?',rows(3,4,3)+eq('12 ÷ 3 = ?'),[3,4,6],4,'Each child gets 4 shells. Three fours make twelve.'],
      pack:['We have 12 shells. Put 4 in each bag. Each row is a full bag.',rows(3,4,3),
        'How many bags do we need?',rows(3,4,3)+eq('12 ÷ 4 = ?'),[2,3,4],3,'Three bags hold 12 shells.'],
      family:['Two factors and a product are a fact family. Turn the array to swap the factors.',rows(4,3,4)+eq('4 × 3 = 12'),
        'Start with the whole to divide. Which number is missing?',rows(3,4,3)+eq('12 ÷ 3 = ?'),[3,4,9],4,'3 × 4 = 12, so 12 ÷ 3 = 4.'],
      split:['Count five blue rows first. Each has six dots.',rows(7,6,5)+eq('5 × 6 = 30'),
        'Two gold rows make twelve more. How many in all?',rows(7,6,5)+eq('30 + 12 = ?'),[32,36,42],42,'7 × 6 = 42. Splitting rows keeps the total the same.'],
      square:['A square has as many rows as columns.',rows(3,3,3)+eq('3 × 3 = 9'),
        'How many dots in this larger square?',rows(5,5,5)+eq('5 × 5 = ?'),[10,20,25],25,'The square of 5 is 25.'],
      recall:['For a tricky fact, start with a fact you know. Ten eights make eighty.',eq('10 × 8 = 80'),
        'Nine eights are one group of eight less.',eq('80 − 8 = ?'),[72,78,88],72,'9 × 8 = 72. Check by adding eight.'],
      price:['Each card costs 7 cents. Three cards mean three equal groups.',rows(3,7,3),
        'How many cents for all three?',eq('3 × 7 = ?'),[10,21,28],21,'Three groups of seven cost 21 cents.'],
      factor:['A missing factor tells how many groups fit. Try dividing.',eq('? × 6 = 24'),
        'How many rows of six fit in 24?',rows(4,6,4)+eq('24 ÷ 6 = ?'),[3,4,6],4,'4 × 6 = 24. Put the answer back to check.'],
      dividend:['The first number in division is the whole. Multiply to put the parts together.',eq('? ÷ 4 = 7'),
        'Four groups of seven make how many?',rows(4,7,4)+eq('4 × 7 = ?'),[11,24,28],28,'28 ÷ 4 = 7.'],
      divisor:['A class shares 30 cards. Each child gets 5. How many children?',eq('30 ÷ ? = 5'),
        'Find the number of groups of five.',rows(6,5,5)+eq('30 ÷ 5 = ?'),[5,6,7],6,'Six children get five cards each. 30 ÷ 6 = 5.'],
      bigFamily:['One multiplication fact gives you two division facts.',eq('8 × 9 = 72')+eq('72 ÷ 9 = 8'),
        'Now swap the factors. What is the other division fact?',eq('72 ÷ 8 = ?'),[7,8,9],9,'9 × 8 = 72, so 72 ÷ 8 = 9.'],
      four:['Check the sign first. Adding joins two parts. Multiplying joins equal groups.',eq('4 + 3 = 7')+eq('4 × 3 = 12'),
        'Subtracting takes away. Dividing shares equally. Share twelve among four.',eq('12 ÷ 4 = ?'),[3,8,16],3,'4 × 3 = 12. Subtracting 4 instead would leave 8.'],
      tens:['Three tens times four gives twelve tens.',eq('3 × 4 = 12'),
        'How much are twelve tens?',columns(1,2,0)+eq('30 × 4 = ?'),[12,34,120],120,'Twelve tens are one hundred and two tens.'],
      plain:['Split 23 into 20 and 3. Double each part.',bond(23,20,3)+eq('23 × 2'),
        'Put the two products together.',eq('40 + 6 = ?'),[43,46,64],46,'23 × 2 = 46.',workedSteps({prompt:'23 × 2'},46)],
      carryProduct:['For 27 × 3, start with 7 × 3 = 21. Write one in the ones place. Carry two tens.',columns(null,2,1),
        'Multiply two tens by three. Add the two extra tens. What is the whole product?',eq('60 + 21 = ?'),[61,71,81],81,'27 × 3 = 81.',workedSteps({prompt:'27 × 3'},81)],
      large:['For 126 × 4, multiply the hundreds, tens and ones.',columns(1,2,6)+eq('126 × 4'),
        'Add the three partial products.',eq('400 + 80 + 24 = ?'),[484,504,524],504,'126 × 4 = 504.',workedSteps({prompt:'126 × 4'},504)],
      shortDivision:['Divide 84 by 4. Start with eight tens. Each group gets two tens.',columns(null,8,4)+eq('80 ÷ 4 = 20'),
        'Share four ones among four groups. Add one more to each share.',eq('84 ÷ 4 = ?'),[12,20,21],21,'21 × 4 = 84.',workedSteps({prompt:'84 ÷ 4'},21)],
      longDivision:['Divide 168 by 7. Start with 16 tens. Each group gets two tens, with two tens left.',eq('16 − 14 = 2'),
        'Bring down 8. Now 28 ones shared seven ways gives four ones each. What is the quotient?',eq('20 + 4 = ?'),[22,24,28],24,'168 ÷ 7 = 24.',workedSteps({prompt:'168 ÷ 7'},24)],
      leftover:['Pack 17 eggs, five to a box. Three full boxes hold 15 eggs.',bar(17,15,'?',83),
        'How many eggs are left over? Give just the remainder.',eq('17 − 15 = ?'),[2,3,5],2,'17 ÷ 5 = 3 R 2. The two extras do not fill a box.'],
      full:['We have 17 eggs. A box holds five. Count only full boxes.',rows(3,5,3)+stars(0,2),
        'How many complete groups of five can you make?',eq('17 ÷ 5'),[2,3,4],3,'Three boxes use 15 eggs. Two more eggs are left over.'],
      area:['Area counts the square tiles inside a shape. Each dot stands for one tile.',rows(3,5,3),
        'Three rows of five tiles cover the floor. How many tiles?',eq('3 × 5 = ?'),[8,15,16],15,'The floor covers 15 square tiles.'],
      perimeter:['To walk around a rectangle, count every side. Two long sides are 6 meters each and two short sides are 3 each.',eq('6 + 3 + 6 + 3'),
        'One long side and one short side total nine meters. Double that.',eq('2 × 9 = ?'),[9,12,18],18,'The perimeter is 18 meters.'],
      minutes:['Each song lasts five minutes. Four songs make four groups of five minutes.',rows(4,5,4),
        'How many minutes for all four songs?',eq('4 × 5 = ?'),[9,15,20],20,'The four songs last 20 minutes.'],
      metric:['One meter equals 100 centimeters. Three meters make 300 centimeters.',eq('3 × 100 = 300'),
        'Add 25 centimeters. How many centimeters in all?',eq('300 + 25 = ?'),[28,325,350],325,'3 m and 25 cm is 325 cm.'],
      multiple:['Jo has 6 shells. Sam has three times as many. Each row has as many as Jo has.',rows(3,6,3),
        'How many shells does Sam have?',eq('3 × 6 = ?'),[9,12,18],18,'Three times as many means three equal groups.'],
      change:['I buy four cards at 9 cents each. First find the cost.',eq('4 × 9 = 36'),
        'I started with 100 cents. How many cents are left?',bar(100,36,'?',36)+eq('100 − 36 = ?'),[54,64,74],64,'36 + 64 = 100. I have 64 cents left.'],
      productPlus:['Three bags have eight marbles each. Count the bags first.',eq('3 × 8 = 24'),
        'I find five loose marbles. How many in all?',bar('?',24,5,78)+eq('24 + 5 = ?'),[27,29,39],29,'The five extra marbles count only once.'],
      differenceShare:['Save 4 of 28 rolls. Find how many are left to share.',bar(28,4,24,18)+eq('28 − 4 = 24'),
        'Share those 24 rolls among 6 friends. How many each?',eq('24 ÷ 6 = ?'),[3,4,6],4,'Six groups of four use all 24 rolls.'],
      sumShare:['Add 12 red beads and 18 blue beads. Both colors belong in the total.',bar(30,12,18,40),
        'Share 30 beads among five friends. How many each?',eq('30 ÷ 5 = ?'),[5,6,8],6,'Five groups of six use all thirty beads.'],
      capstone:['Read the last question twice. Does it ask for the whole, one share, or what is left?',eq('4 × 8 = 32'),
        'Four baskets held 8 apples each. After 5 were eaten, how many were left?',bar(32,5,'?',18)+eq('32 − 5 = ?'),[13,27,37],27,'Find the total first, then subtract what was eaten.']
    };
    const [intro, model, ...check] = examples[topic];
    return [show(intro,model),ask(...check)];
  }

  // Each picture teaches the same move the child will try with new numbers.
  // Build just the selected pair of pages, including its replayable models.
  function bearPages(topic) {
    const demo = (text, model, ...check) => [show(text, model, 'Your turn'), ask(...check)];
    switch(topic) {
      case 'kStepsUp':
        return demo('Count up by one. After 8 comes 9, then 10.',line(1,2,[7,8,9,10,11]),
          'Count up from 11. What comes after 12?',line(1,2,[11,12,'?',14,15]),
          [12,13,14],13,'11, 12, 13, 14, 15. Each step adds one.');
      case 'kStepsDown':
        return demo('Count down by one. Say 10, 9, 8, 7, 6.',line(0,1,[10,9,8,7,6]),
          'Start at 15. Count down one step. What comes next?',line(0,1,[15,'?',13,12,11]),
          [13,16,14],14,'15, 14, 13, 12, 11. Each step takes one away.');
      case 'kStepsMore':
        return demo('Start at 8. Take two steps to the right. Say 9, 10.',line(1,3,[7,8,9,10,11])+eq('8 + 2 = 10'),
          'What is two more than 12?',line(1,3,[11,12,13,'?',15])+eq('12 + 2 = ?'),
          [14,13,15],14,'Start at 12. One step to 13, one more to 14.');
      case 'kStepsLess':
        return demo('Start at 11. Take two steps to the left. Say 10, 9.',line(3,1,[8,9,10,11,12])+eq('11 − 2 = 9'),
          'What is two less than 16?',line(3,1,[13,'?',15,16,17])+eq('16 − 2 = ?'),
          [15,14,18],14,'Start at 16. One step to 15, one more to 14.');
      case 'kTeensBuild':
        return demo('Two full rows make ten. Count on three more. Say 11, 12, 13.',stars(10,3)+eq('10 + 3 = 13'),
          'What is one ten and six more?',stars(10,6)+eq('10 + 6 = ?'),
          [6,15,16],16,'One ten and six ones make 16.');
      case 'kTeensExtra':
        return demo('Here are 14 stars. Cover the ten blue stars. Four gold stars are left.',stars(10,4)+eq('10 + 4 = 14'),
          'Here are 17 stars. How many more than ten?',stars(10,7)+eq('10 + ? = 17'),
          [7,10,17],7,'Seven gold stars go with the ten blue stars to make 17.');
      case 'kTeensBack':
        return demo('Keep the first ten stars. Cross out the last two to get back to ten.',stars(12,0,2)+eq('12 − 2 = 10'),
          'Start with 15 stars. How many must go to leave ten?',stars(10,5)+eq('15 − ? = 10'),
          [4,5,10],5,'Take away the five gold stars. Ten blue stars stay.');
      case 'kCompareBetween':
        return demo('Count one more than 8. It is 9, right between 8 and 10.',line(0,1,[8,9,10]),
          'Which number goes between 13 and 15?',line(0,1,[13,'?',15]),
          [12,16,14],14,'13, 14, 15. The number in between is 14.');
      case 'kCompareMiddle':
        return demo('Put 7, 3 and 9 in order. Start with the smallest. Now 7 is in the middle.',eq('7 · 3 · 9')+eq('3 → 7 → 9'),
          'Look at 12, 5 and 8. Which comes in the middle when you count up?',eq('12 · 5 · 8')+eq('5 → ? → 12'),
          [12,5,8],8,'5, 8, 12. Eight is bigger than 5 and smaller than 12.');
      case 'kCompareMore':
        return demo('Sam has 5 stars. Jo has 3. Match them in pairs. Sam has 2 extra.',stars(5)+stars(0,3)+eq('5 − 3 = 2'),
          'Sam has 4 stars. Jo has 3. How many more does Sam have?',stars(4)+stars(0,3),
          [1,3,4],1,'Three pairs match. Sam has one extra star.');
      case 'kCompareFewer':
        return demo('Jo has 2 stars. Sam has 5. Jo needs 3 to catch up. She has 3 fewer.',stars(2,0,0,5)+stars(0,5)+eq('2 + 3 = 5'),
          'Jo has 3 stars. Sam has 5. How many fewer does Jo have?',stars(3,0,0,5)+stars(0,5),
          [3,2,5],2,'Two empty spots mean Jo has two fewer stars.');

      case 'kPartsJoin':
        return demo('Start with four blue stars. Count on two more. Say 5, 6.',stars(4,2)+eq('4 + 2 = 6'),
          'Put five blue stars and three gold stars together. How many in all?',stars(5,3)+eq('5 + 3 = ?'),
          [7,9,8],8,'Start at 5. Count 6, 7, 8. Eight stars in all.');
      case 'kPartsSplit':
        return demo('Seven stars split into two groups. Three hide. Four stay.',stars(7,0,3)+eq('7 − 3 = 4'),
          'Nine stars shine. Two hide. How many stay?',stars(9,0,2)+eq('9 − 2 = ?'),
          [7,8,9],7,'Nine take away two leaves seven bright stars.');
      case 'kPartsEnd':
        return demo('We need six stars. We have four. Count two more. Say 5, 6.',stars(4,2)+eq('4 + 2 = 6'),
          'Start with five. How many more make nine?',stars(5,0,0,9)+eq('5 + ? = 9'),
          [3,4,5],4,'Four empty spots. Five and four make nine.');
      case 'kPartsStart':
        return demo('The first part is missing. Find it by taking 2 away from the whole, 7.',bond(7,5,2)+eq('5 + 2 = 7'),
          'What goes with 3 to make 9? Take 3 from 9.',bond(9,'?',3)+eq('? + 3 = 9'),
          [6,5,9],6,'9 minus 3 is 6. Check it. Six and three make nine.');
      case 'kFamilyTurn':
        return demo('Swap the parts. Two and five make seven. Five and two still make seven.',stars(2,5)+eq('2 + 5 = 5 + 2'),
          'Swap 4 and 3. Which number now comes last?',stars(4,3)+eq('4 + 3 = 3 + ?'),
          [3,7,4],4,'The 4 moved to the end. Both sides make 7.');
      case 'kFamilyUndo':
        return demo('Five and two make seven. Take the two back off. Five stay.',stars(5,2,2)+eq('7 − 2 = 5'),
          'Six and three make nine. Take three away. How many stay?',stars(6,3,3)+eq('9 − 3 = ?'),
          [3,6,9],6,'Taking away the three you added brings you back to six.');
      case 'kFamilyGone':
        return demo('We had 8 stars. Now 5 shine. Count the 3 that went away.',stars(8,0,3)+eq('8 − 3 = 5'),
          'We had 9 stars. Now 7 shine. How many went away?',stars(7,0,0,9)+eq('9 − ? = 7'),
          [2,7,9],2,'Two went away. Seven bright stars and two empty spots make nine.');
      case 'kFamilyWhole':
        return demo('Three stars went away. Four stayed. Add the three back to find the start.',bar(7,4,3,57)+eq('4 + 3 = 7'),
          'Two stars went away. Six stayed. How many were there at first?',bar('?',6,2,75)+eq('? − 2 = 6'),
          [4,6,8],8,'Put the two back with the six. There were eight stars.');
      case 'kTwinsDouble':
        return demo('Double six. Put six dots in each of two rows. Count all twelve.',rows(2,6,1)+eq('6 + 6 = 12'),
          'Double seven. How many dots in both rows?',rows(2,7,1)+eq('7 + 7 = ?'),
          [14,12,15],14,'Seven and seven make fourteen.');
      case 'kTwinsPlus':
        return demo('Add 5 and 6. Double 5 to make 10. Six has one extra, so add 1.',stars(5,6)+eq('10 + 1 = 11'),
          'Add 6 and 7. Double 6 is 12. What is one more?',stars(6,7)+eq('6 + 7 = ?'),
          [12,13,14],13,'Six and six make twelve. One extra makes thirteen.');
      case 'kTwinsHalf':
        return demo('Share 10 dots between two friends. Give each the same number. Five each!',rows(2,5,1)+eq('5 + 5 = 10'),
          'Share 16 dots fairly. How many dots are in just one row?',rows(2,8,1)+eq('? + ? = 16'),
          [7,16,8],8,'Each friend gets eight dots. Eight and eight make sixteen.');
      case 'kMakeTenFill':
        return demo('Fill two rows of five. Seven blue stars need three gold stars to make ten.',stars(7,3)+eq('7 + 3 = 10'),
          'Six stars are here. How many more will fill both rows?',stars(6,0,0,10)+eq('6 + ? = 10'),
          [4,5,6],4,'Four more fill the empty spots. Six and four make ten.');
      case 'kMakeTenTwenty':
        return demo('The first ten is full. Here are seven more. Add three to fill the next ten.',stars(10)+stars(7,3)+eq('17 + 3 = 20'),
          'Start at 14. How many more fill the second ten?',stars(10)+stars(4,0,0,10)+eq('14 + ? = 20'),
          [4,6,10],6,'Four stars and six more fill the second ten. Two tens make twenty.');
      case 'kMakeTenThree':
        return demo('Add 8, 4 and 2. Pair 8 with 2 to make ten. Add the 4 last.',stars(8,2)+eq('8 + 4 + 2')+eq('10 + 4 = 14'),
          'Add 7, 5 and 3. Make ten with 7 and 3. Now add 5.',stars(7,3)+eq('7 + 5 + 3 = ?'),
          [10,12,15],15,'Seven and three make ten. Ten and five make fifteen.');
      case 'kMakeTenBack':
        return demo('Start with two tens. Take 4 from the second ten. There are 10 and 6 left.',stars(10)+stars(10,0,4)+eq('20 − 4 = 16'),
          'Take 3 from 20. Keep the first ten. How many are left in all?',stars(10)+stars(10,0,3)+eq('20 − 3 = ?'),
          [17,7,13],17,'Ten and seven are left. That makes seventeen.');

      case 'kBridgeNine':
        return demo('Add 4 to 9. Use one gold star to make ten. Three more make 13.',stars(9,1)+stars(0,3)+eq('9 + 4 = 13'),
          'Add 6 to 9. Use one to make ten. Now add the other five.',stars(9,1)+stars(0,5)+eq('9 + 6 = ?'),
          [14,15,16],15,'Six is one and five. Nine and one make ten. Ten and five make fifteen.');
      case 'kBridgeEight':
        return demo('Add 5 to 8. Use two to finish the ten. Add the last three.',stars(8,2)+stars(0,3)+eq('8 + 5 = 13'),
          'Add 4 to 8. Use two to make ten. What do you get with the other two?',stars(8,2)+stars(0,2)+eq('8 + 4 = ?'),
          [10,14,12],12,'Eight and two make ten. Add two more to get twelve.');
      case 'kBridgeOver':
        return demo('Add 5 to 7. Split 5 into 3 and 2. Use 3 to make ten. Two more make 12.',stars(7,3)+stars(0,2)+eq('7 + 5 = 12'),
          'Add 7 to 6. Use four to finish the ten. Now count on three.',stars(6,4)+stars(0,3)+eq('6 + 7 = ?'),
          [13,11,14],13,'Six and four make ten. Three more make thirteen.');
      case 'kBridgeBack':
        return demo('Take 5 from 12. Take 2 to reach ten. Then take 3 more to land on 7.',bond(5,2,3)+eq('12 − 2 = 10')+eq('10 − 3 = 7'),
          'Take 5 from 13. Take away 3 to reach ten. Now take 2 more.',stars(10,0,2)+eq('10 − 2 = ?'),
          [7,8,10],8,'Three and two make five. Taking those steps back from thirteen leaves eight.');
      case 'kTeenFactsAdd':
        return demo('Add 4 to 12. Keep the ten. Two ones and four more make six ones.',stars(10)+stars(2,4)+eq('12 + 4 = 16'),
          'Add 5 to 13. Keep the ten. Count the ones together.',stars(10)+stars(3,5)+eq('13 + 5 = ?'),
          [8,17,18],18,'Three and five make eight. One ten and eight ones make eighteen.');
      case 'kTeenFactsTake':
        return demo('Take 3 from 17. Keep the ten. Cross out three of the seven extra stars.',stars(10)+stars(7,0,3)+eq('17 − 3 = 14'),
          'Take 2 from 16. How many stars are left in all?',stars(10)+stars(6,0,2)+eq('16 − 2 = ?'),
          [14,4,18],14,'Six minus two is four. Ten and four make fourteen.');
      case 'kTeenFactsGap':
        return demo('Count the hops from 12 to 15. Say 13, 14, 15. That took three hops.',line(0,3,[12,13,14,15])+eq('12 + 3 = 15'),
          'How many hops from 14 to 18? Count each new number.',line(0,4,[14,15,16,17,18])+eq('14 + ? = 18'),
          [3,4,5],4,'15, 16, 17, 18. Four hops take you from 14 to 18.');
      case 'kTeenFactsFamily':
        return demo('Six and eight make fourteen. If eight go away, six stay.',bond(14,6,8)+eq('6 + 8 = 14')+eq('14 − 8 = 6'),
          'Seven stars stay out of fifteen. How many went away? Count on from seven.',stars(7,8)+eq('15 − ? = 7'),
          [7,9,8],8,'Seven and eight make fifteen. Take away eight to leave seven.');

      case 'kHopsPairs':
        return demo('A pair is two. Each row adds a pair. Count the dots by twos.',rows(4,2,4)+eq('2 · 4 · 6 · 8'),
          'Five pairs of dots. Count by twos. How many dots in all?',rows(5,2,5)+eq('2 · 4 · 6 · 8 · ?'),
          [10,5,9],10,'Two, four, six, eight, ten. Five pairs make ten.');
      case 'kHopsTwo':
        return demo('Hop by two. Start at 12. Each hop skips one number.',line(1,2,[12,14,16,18,20])+eq('14 + 2 = 16'),
          'Keep hopping by two. What comes after 22?',line(1,2,[20,22,'?',26,28]),
          [23,24,25],24,'Twenty-two, skip twenty-three, land on twenty-four.');
      case 'kHopsFive':
        return demo('Count five fingers on each hand. Two hands make ten. Three make fifteen.',rows(3,5,3)+line(1,2,[5,10,15]),
          'Take hops of five. Which number comes after 30?',line(1,2,[25,30,'?',40,45]),
          [31,40,35],35,'Thirty and five more make thirty-five. Five more make forty.');
      case 'kHopsTen':
        return demo('Each row holds ten dots. Count the rows by tens.',rows(4,10,4)+line(2,3,[10,20,30,40]),
          'Keep counting by tens. What comes after 70?',line(1,2,[60,70,'?',90,100]),
          [80,71,90],80,'Seven tens and one more ten make eight tens. That is eighty.');
      case 'kBundlesBuild':
        return demo('Each stick holds ten cubes. Three sticks make thirty. Add two loose cubes.',tenBlocks(32)+eq('30 + 2 = 32'),
          'Two sticks of ten and five loose cubes. How many cubes in all?',tenBlocks(25)+eq('20 + 5 = ?'),
          [7,25,20],25,'Two tens make twenty. Five ones make it twenty-five.');
      case 'kBundlesTens':
        return demo('Read 24. The first digit is 2. Each stick is one ten. See the two sticks?',tenBlocks(24)+columns(null,2,4),
          'How many full tens are in 43? Count just the sticks.',tenBlocks(43)+eq('43'),
          [3,40,4],4,'There are four full tens. They are worth forty.');
      case 'kBundlesOnes':
        return demo('Read 35. The last digit is 5. It tells us there are five loose cubes.',tenBlocks(35)+columns(null,3,5),
          'How many loose ones are in 24? Leave the sticks together.',tenBlocks(24)+eq('24'),
          [4,2,20],4,'Two tens and four loose ones make twenty-four.');
      case 'kBundlesCompare':
        return demo('32 and 36 both have three tens. Six ones are more than two. So 36 is biggest.',eq('29 · 32 · 36')+columns(null,3,6)+eq('36'),
          'Which is smallest, 42, 38 or 35? Look at the tens first, then the ones.',eq('42 · 38 · 35'),
          [42,35,38],35,'Both 35 and 38 have three tens. Five ones are fewer than eight.');
      case 'kBiggerSteps':
        return demo('After 29, one more finishes a new ten. Now you are at 30.',line(1,2,[28,29,30,31]),
          'Go back one step. What number comes just before 40?',line(2,1,[38,'?',40,41]),
          [41,30,39],39,'Thirty-nine comes just before forty. Count up to check.');
      case 'kBiggerMore':
        return demo('Add ten to 23. Two tens become three tens. Keep the three ones.',line(1,2,[13,23,33,43])+eq('23 + 10 = 33'),
          'What is ten more than 34? Keep the four ones.',line(2,3,[14,24,34,'?'])+eq('34 + 10 = ?'),
          [44,35,24],44,'Four tens and four ones make forty-four.');
      case 'kBiggerLess':
        return demo('Take ten from 45. Four tens become three tens. Keep the five ones.',line(3,2,[15,25,35,45])+eq('45 − 10 = 35'),
          'What is ten less than 32? Keep the two ones.',line(2,1,[12,'?',32,42])+eq('32 − 10 = ?'),
          [31,22,42],22,'Two tens and two ones make twenty-two.');
      case 'kBiggerOnes':
        return demo('Add 3 to 24. Keep two tens. Count up three ones. Say 25, 26, 27.',line(0,3,[24,25,26,27])+eq('24 + 3 = 27'),
          'Take 3 from 38. Keep three tens. Count back three ones.',line(3,0,['?',36,37,38])+eq('38 − 3 = ?'),
          [36,31,35],35,'Count back from 38. Say 37, 36, 35.');

      case 'kStoriesJoin':
        return demo('Jo picks 8 apples. Sam picks 4. Put both parts together to find all 12.',bar(12,8,4,67)+eq('8 + 4 = 12'),
          'Jo picks 9 apples. Sam picks 5. How many apples in all?',bar('?',9,5,64)+eq('9 + 5 = ?'),
          [14,4,15],14,'Nine and one make ten. Four more make fourteen apples.');
      case 'kStoriesTake':
        return demo('Thirteen ducks swim. Three go home. Take them away. Ten ducks stay.',stars(13,0,3)+eq('13 − 3 = 10'),
          'Fifteen ducks swim. Four go home. How many still swim?',stars(15,0,4)+eq('15 − 4 = ?'),
          [9,11,19],11,'Four ducks left. Eleven are still swimming.');
      case 'kStoriesGap':
        return demo('A box holds 12 toys. Nine are cars. The other 3 are trains.',bar(12,9,3,75)+eq('9 + 3 = 12'),
          'A box holds 14 toys. Eight are cars. The rest are trains. How many trains?',bar(14,8,'?',57)+eq('8 + ? = 14'),
          [5,8,6],6,'Count two to reach ten, then four more. Six toys are trains.');
      case 'kStoriesCompare':
        return demo('Sam has 15 stars. Jo has 11. The blue stars match. Sam has four extra gold stars.',stars(11,4)+eq('15 − 11 = 4'),
          'Sam has 16 stars. Jo has 13. How many fewer does Jo have?',stars(13,3)+eq('16 − 13 = ?'),
          [3,13,16],3,'Thirteen match. Sam has three extra, so Jo has three fewer.');
      case 'kStoriesMix':
        return demo('Read the question. Nine birds sit. Three join. How many now? Add to find all 12.',bar(12,9,3,75)+eq('9 + 3 = 12'),
          'Now 5 of the 12 birds fly away. How many stay? Find the part left.',bar(12,5,'?',42)+eq('12 − 5 = ?'),
          [5,7,17],7,'Five flew away, so take away five. Seven birds stay.');
    }
  }

  function extendedCard(level) {
    const pages=level.topic==='fluency'
      ? [type(level.coach, level.samples[0]), type('Read the next group first. Now type it at a steady pace.',level.samples[1])]
      : kid==='bear' ? bearPages(level.topic) : mathPages(level.topic);
    return {title:level.title,pages,level};
  }

  function topic() {
    const n = selection.level || profile[subject].current;
    const drill = selection.mode === 'drill';
    if(kid==='bear' && subject==='math' && (drill || (n>=31 && n<=39)))return 'workbook'+(drill?n:n-30);
    if(!drill && profile[subject].levels[n-1]?.topic) return 'extended'+n;
    if(subject === 'typing') {
      if(drill) return ['reach','number','stops','shift','words','space','sentence','sentence','fingers'][n-1];
      if(n === 1) return 'home';
      if(kid === 'bear') return n <= 6?'fingers':n <= 19?'reach':n <= 23?'words':'space';
      if(n <= 6) return 'fingers';
      if(n === 7) return 'space';
      if(n <= 18) return 'reach';
      if(n <= 20) return 'words';
      if(n <= 22) return 'number';
      if(n <= 24) return 'shift';
      return [26,27].includes(n)?'stops':'sentence';
    }
    if(drill) return ['bridge','back','trade','bigAdd','six','seven','eight','nine','product','long','remainder','times','divide'][n-1];
    const levels = kid === 'bear'
      ? 'count count steps steps steps steps compare compare add take bonds story zero double add take add take ten story bonds count count teen teen steps compare double story teen'
      : 'add take ten double bridge back bridge bonds story place place place place ten bridge back carry trade carry trade story place place bigAdd bigTake bigAdd bigTake zeros story bigTake';
    return levels.split(' ')[n-1];
  }

  function book() {return subject === 'math' ? mathBook() : typingBook();}
  function library() {
    const items = Object.entries(book()).map(([key,t])=>btn('lsOpen:'+key,
      '<b>'+esc(t.badge)+'</b><span>'+esc(t.title)+'</span>'+icon('arrowRight',17),'ls-topic')).join('');
    const extra = profile[subject].levels.filter(l=>l.topic);
    const more = extra.map(l=>btn('lsOpen:extended'+l.id,
      '<b>'+l.id+'</b><span>'+esc(l.title)+'</span>'+icon('arrowRight',17),'ls-topic')).join('');
    const range = extra.length ? extra[0].id+'–'+extra[extra.length-1].id : '';
    page('Learn '+trackName(subject).toLowerCase(),
      '<p class="desc">Pick a little lesson. Take as long as you like.</p><div class="ls-library">'+items+'</div>'+
      (more?'<details><summary class="inline-link">More lessons · '+range+'</summary><div class="ls-library">'+more+'</div></details>':''),'lesson');
  }
  function open(key, fromSelection=false) {
    picked = fromSelection;
    lesson = key.startsWith('extended') ? extendedCard(profile[subject].levels[Number(key.slice(8))-1]) : book()[key];
    go(0);
  }
  function go(number) {
    step = number;
    cursor = 0;
    solved = false;
    paint();
  }

  function keyboard(target) {
    const ch = target[cursor] || '';
    const shift = ch !== ch.toLowerCase() || Boolean(shiftedKeys[ch]);
    const cap = shiftedKeys[ch] || ch.toUpperCase();
    const highlight = (key,title) => key===cap && !solved
      ? btn('lsTap',title,'ls-lit','aria-label="Type '+esc(ch===' '?'space':ch)+'"')
      : '<span>'+title+'</span>';
    const word = Array.from(target, (key,i) =>
      '<i class="'+(i<cursor?'done':i===cursor?'now':'')+'">'+esc(key===' '?'␣':key)+'</i>').join('');
    const keyRows = ['1234567890-=','QWERTYUIOP',"ASDFGHJKL;'",'ZXCVBNM,./'].map(row=>
      '<div>'+Array.from(row,key=>highlight(key,esc(key))).join('')+'</div>').join('');
    return '<div class="ls-word">'+word+'</div><div class="ls-keyboard">'+keyRows+
      '<div><span class="'+(shift?'ls-lit':'')+'">Shift</span>'+highlight(' ','Space')+
      '<span class="'+(shift?'ls-lit':'')+'">Shift</span></div></div>';
  }

  const editingKeys = {ArrowLeft:'←', ArrowRight:'→', Backspace:'⌫ Backspace', Enter:'↵ Enter'};
  function editingModel(p) {
    const line='<i class="ls-caret"></i>';
    const letters=Array.from(p.word,(ch,i)=>(!solved && i===p.at?line:'')+
      (ch==='x'?'<b>x</b>':ch)).join('');
    const label='Letters '+p.word.split('').join(' ')+'. Cursor after '+p.word[p.at-1]+'. '+p.text;
    const keys=Object.entries(editingKeys).map(([key,title])=>p.key===key && !solved
      ? btn('lsEdit',title,'ls-lit','aria-label="'+key+'"')
      : '<span>'+title+'</span>').join('');
    return '<div class="ls-goal">Make the word <b>cat</b></div>'+
      '<div class="ls-editor" role="group" '+(solved?'aria-label="cat, new line"':'tabindex="0" aria-label="'+esc(label)+'"')+'>'+
      letters+(solved?'<br>'+line:p.at===p.word.length?line:'')+'</div>'+
      '<div class="ls-edits">'+keys+'</div>';
  }

  function editKey(key) {
    if(solved) return;
    if(lesson.pages[step].key!==key) {
      const feedback=$('.ls-feedback');
      feedback.textContent='Try the yellow key.';
      feedback.classList.add('retry');
    } else if(step+1<lesson.pages.length) {
      bell([659],.025);
      go(step+1);
    } else {
      solved=true;
      bell([523,659,784]);
      paint();
    }
  }

  // Bind only to this focusable word. Tab takes the child to ordinary buttons,
  // where Enter, Space and the arrow keys keep their usual browser behavior.
  function focusEditor() {
    const editor=$('.lesson .ls-editor');
    editor.addEventListener('keydown', event=>{
      if(event.ctrlKey || event.altKey || event.metaKey || event.shiftKey ||
         event.isComposing || !Object.hasOwnProperty.call(editingKeys,event.key)) return;
      event.preventDefault();
      if(!event.repeat && !busy) editKey(event.key);
    });
    editor.focus({preventScroll:true});
  }

  function playButton() {
    if(picked) return selection.mode==='timed'
      ? btn('lsBack','Choose time '+icon('clock',18),'primary')
      : btn('start',icon('play',17)+' Jump in','primary');
    if(profile.active) return btn('resume',icon('play',17)+' Resume','primary');
    if(lesson.level && !lesson.level.locked) {
      return btn('choose:level:'+lesson.level.id,'Practice '+icon('arrowRight',18),'primary');
    }
    const practice=lesson.drill && profile[subject].drills[lesson.drill-1];
    return practice ? btn('choose:drill:'+practice.id,'Practice '+icon('arrowRight',18),'primary')
      : btn('levels','Pick a level '+icon('map',18),'primary');
  }
  function paint() {
    const p=lesson.pages[step], last=step===lesson.pages.length-1;
    const ready=solved || p.next;
    const next=last ? playButton() : btn('lsNext',(p.next||'Next')+icon('arrowRight',19),'primary');
    const dots=repeat(lesson.pages.length,i=>'<i class="'+(i===step?'active':i<step?'past':'')+'"></i>');
    const picks = p.choices && !solved ? '<div class="actions ls-options">'+p.choices.map(v=>
      btn('lsPick:'+v,v,'soft')).join('')+'</div>' : '';
    const repeats = last && solved ? btn('lsAgain',icon('refresh',18)+' Again','soft')
      : step ? btn('lsPrev',icon('arrowLeft',18)+' Back a step','inline-link') : '';
    const bottom = ready ? '<div class="actions">'+repeats+next+'</div>' : repeats;
    const help = p.key ? 'Use your keyboard or tap the yellow key. No score.'
      : p.target ? 'Type on your keyboard or tap the lit key.' : 'Pick your answer.';
    const feedback = solved ? icon('check',20)+' '+esc(p.why||'You did it!') : ready?'':help;
    page(esc(lesson.title),`
      <div class="ls-progress" aria-label="Step ${step+1} of ${lesson.pages.length}">${dots}</div>
      <div class="ls-directions"><p>${esc(p.text)}</p>${btn('lsRead',icon('sound',20),'ls-read','aria-label="Read aloud"')}</div>
      <div class="ls-model">${p.key?editingModel(p):p.target?keyboard(p.target):p.model}</div>
      ${picks}
      <p class="ls-feedback${solved?' solved':''}" role="status">${feedback}</p>
      ${solved && p.worked ? p.worked : ''}
      ${bottom}
      ${picked && !last ? btn('lsBack','Back to practice','inline-link ls-exit') : ''}
    `,'lesson','lsBack');
    showModel($('.ls-model'), {before:step?lesson.pages[step-1].model||'':'',target:p.target,automatic:!solved&&!p.target});
    if(p.key && !solved) focusEditor();
  }
  function tryAnswer(value) {
    if(solved) return;
    const p=lesson.pages[step];
    if(p.target ? value === p.target[cursor] : Number(value)===p.answer) {
      if(!p.target || ++cursor===p.target.length) {
        solved=true;
        bell([523,659,784]);
      } else bell([659],.025);
      paint();
    } else {
      const hint=$('.ls-feedback');
      hint.textContent=p.target?'Find the yellow key. Try again.':'Take another look. Try again.';
      hint.classList.add('retry');
    }
  }
  document.addEventListener('keydown', event=>{
    if(view!=='page' || !$('.lesson .ls-keyboard') || busy || solved || event.ctrlKey ||
        (event.key===' ' && event.target.closest('button')) ||
        event.altKey || event.metaKey || event.key.length!==1) return;
    event.preventDefault();
    if(!event.repeat) tryAnswer(event.key);
  });
  Object.assign(actions,{
    learn:library, teach:()=>open(topic(),true), lsOpen:name=>open(name),
    lsBack:()=>picked ? choose(selection.mode,selection.level,selectionBack) : library(),
    lsNext:()=>go(step+1), lsAgain:()=>go(0), lsPrev:()=>go(step-1),
    lsRead:()=>{
      const p=lesson.pages[step];
      say(p.text);
      if(p.key && !solved) $('.lesson .ls-editor').focus({preventScroll:true});
    },
    lsEdit:()=>editKey(lesson.pages[step].key),
    lsPick:tryAnswer, lsTap:()=>tryAnswer(lesson.pages[step].target[cursor])
  });
})();
