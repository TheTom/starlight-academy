'use strict';

// Each page uses its first and last headwords as guide words.
window.dictionaryPages = [
  [
    ['acorn', 'A nut that grows on an oak tree.'],
    ['ant', 'A small insect that lives in a group called a colony.'],
    ['apple', 'A round fruit with a core and seeds in the middle.'],
    ['apron', 'A cover you tie on to keep your clothes clean.']
  ],
  [
    ['bag', 'A soft container for carrying things.'],
    ['ball', 'A round toy you can roll, throw or kick.'],
    ['balloon', 'A thin bag that gets bigger as you blow air into it.'],
    ['banana', 'A long, curved fruit with a peel you pull back.']
  ],
  [
    ['bear', 'A large, furry animal with strong paws and claws.'],
    ['bee', 'An insect that visits flowers to gather food.'],
    ['bell', 'A hollow object that rings when you strike it.'],
    ['bird', 'An animal with feathers, wings and a beak.']
  ],
  [
    ['blanket', 'A large, soft cover that keeps you warm.'],
    ['boat', 'A small craft that carries people across water.'],
    ['book', 'A set of pages held together inside a cover.'],
    ['boot', 'A shoe that covers your ankle or more of your leg.']
  ],
  [
    ['cabin', 'A small, simple house, often made of wood.'],
    ['cake', 'A sweet baked treat often served in slices.'],
    ['candle', 'A stick of wax with a string you light at the top.'],
    ['cap', 'A hat that fits close to your head.']
  ],
  [
    ['car', 'A vehicle with wheels that takes people along roads.'],
    ['carrot', 'A crunchy root vegetable that is often orange.'],
    ['cat', 'A small pet with whiskers that can purr.'],
    ['catch', 'To grab a moving object, like a ball in the air.']
  ],
  [
    ['chair', 'A seat for one person with a back to lean on.'],
    ['clock', 'A device that shows what time it is.'],
    ['coat', 'A warm outer layer you wear over your clothes.'],
    ['cup', 'A small container you drink from.']
  ],
  [
    ['dog', 'A pet that barks and has a keen sense of smell.'],
    ['door', 'A panel you open to enter or leave a room.'],
    ['drum', 'An instrument you beat with your hands or sticks.'],
    ['duck', 'A bird with a wide bill and webbed feet for swimming.']
  ],
  [
    ['eagle', 'A large hunting bird with a hooked beak.'],
    ['ear', 'The part of your body that helps you hear.'],
    ['egg', 'An oval object from which a baby bird can hatch.'],
    ['elbow', 'The joint where your arm bends in the middle.']
  ],
  [
    ['feather', 'One of the light, soft parts covering a bird.'],
    ['fish', 'An animal with fins and gills that lives in water.'],
    ['flag', 'A piece of cloth with a design that stands for a group.'],
    ['flower', 'The part of a plant that can make seeds.']
  ],
  [
    ['forest', 'A large area of land covered with trees.'],
    ['fox', 'A wild animal with a pointed nose and a bushy tail.'],
    ['frog', 'An animal with smooth skin and long legs for jumping.'],
    ['frost', 'Tiny ice crystals that form on cold surfaces.']
  ],
  [
    ['garden', 'A place where people grow flowers or food.'],
    ['glove', 'A hand covering with a space for each finger.'],
    ['goat', 'A farm animal with hooves that likes to climb.'],
    ['grape', 'A small, juicy fruit that grows in bunches on a vine.']
  ],
  [
    ['hand', 'The part at the end of your arm with fingers.'],
    ['hat', 'A covering you wear on your head.'],
    ['heart', 'The muscle that pumps blood through your body.'],
    ['house', 'A building where people live.']
  ],
  [
    ['ice', 'Water that has frozen solid.'],
    ['icicle', 'A hanging spike of ice made by freezing drops of water.'],
    ['igloo', 'A dome-shaped shelter built from blocks of snow.'],
    ['island', 'A piece of land with water all around it.']
  ],
  [
    ['jar', 'A container with a wide opening and a lid.'],
    ['jelly', 'A smooth, sweet spread made from fruit juice.'],
    ['key', 'A small object you fit into a lock to open it.'],
    ['kite', 'A toy that flies in the wind on a long string.']
  ],
  [
    ['lake', 'A large body of water surrounded by land.'],
    ['leaf', 'A flat part of a plant that uses light to make food.'],
    ['lemon', 'A yellow fruit with very sour juice.'],
    ['lion', 'A large wild cat that can roar.']
  ],
  [
    ['map', 'A drawing that shows where places are.'],
    ['milk', 'A white liquid that cows make to feed their young.'],
    ['mitten', 'A hand covering that keeps four fingers together.'],
    ['moon', 'A round object in space that travels around a planet.']
  ],
  [
    ['nest', 'A place a bird builds to hold its eggs.'],
    ['nose', 'The part of your face you smell with.'],
    ['ocean', 'A huge body of salt water.'],
    ['owl', 'A bird with large eyes that often hunts at night.']
  ],
  [
    ['paint', 'A liquid you brush onto a surface to give it color.'],
    ['pan', 'A shallow cooking dish, often with a handle.'],
    ['pear', 'A juicy fruit that is usually wider at the bottom.'],
    ['pencil', 'A writing tool with a thin core that leaves a mark.']
  ],
  [
    ['piano', 'An instrument with black and white keys and strings.'],
    ['pillow', 'A soft cushion for your head when you sleep.'],
    ['pine', 'A tree that grows cones and has leaves like needles.'],
    ['pizza', 'A flat baked crust with toppings such as cheese.']
  ],
  [
    ['queen', 'A chess piece that moves like a rook or a bishop.'],
    ['quilt', 'A bed cover made of layers of cloth sewn together.'],
    ['rabbit', 'A small animal with long ears and a fluffy tail.'],
    ['rain', 'Drops of water that fall from clouds.']
  ],
  [
    ['rainbow', 'An arc of colors made by sunlight in drops of water.'],
    ['ring', 'A small band you wear around a finger.'],
    ['river', 'A wide stream of water flowing across the land.'],
    ['rope', 'A thick, strong cord used to pull or tie things.']
  ],
  [
    ['sail', 'A large sheet that catches wind to move a boat.'],
    ['sand', 'Tiny grains of rock or shell, often found on a beach.'],
    ['scarf', 'A long piece of cloth you wrap around your neck.'],
    ['school', 'A place where students learn together.']
  ],
  [
    ['shell', 'A hard outer covering that protects some animals.'],
    ['ship', 'A large boat that carries people or goods.'],
    ['shoe', 'A covering that protects your foot as you walk.'],
    ['shop', 'A place where you can buy things.']
  ],
  [
    ['sled', 'A low seat on runners that slides over snow.'],
    ['snow', 'Soft flakes of ice that fall from clouds.'],
    ['snowball', 'A round lump of snow pressed together.'],
    ['snowman', 'A figure of a person built from snow.']
  ],
  [
    ['star', 'A ball of hot gas in space that gives off light.'],
    ['starfish', 'A sea animal with arms spread out like a star.'],
    ['sun', 'The star that gives our planet light and heat.'],
    ['sunlight', 'The light that reaches us from the sun.']
  ],
  [
    ['table', 'A piece of furniture with a flat top on legs.'],
    ['tail', 'A part that sticks out from the back of an animal.'],
    ['tent', 'A shelter made of fabric held up by poles.'],
    ['tiger', 'A large wild cat with dark stripes.']
  ],
  [
    ['toast', 'Bread made brown and crisp by heating it.'],
    ['train', 'A line of connected cars that move on tracks.'],
    ['tree', 'A tall plant with a woody trunk and branches.'],
    ['truck', 'A road vehicle used to carry heavy loads.']
  ],
  [
    ['umpire', 'A person who checks that players follow the rules in a game.'],
    ['uniform', 'A set of clothes worn by members of the same group.'],
    ['vase', 'A container used to hold cut flowers.'],
    ['violin', 'A small string instrument you play under your chin.']
  ],
  [
    ['wagon', 'A small cart with wheels and a handle for pulling.'],
    ['wave', 'A ridge of water that moves across a lake or sea.'],
    ['whale', 'A large mammal that lives in water and breathes air.'],
    ['wheel', 'A round part that turns to help a vehicle move.']
  ],
  [
    ['window', 'An opening in a wall, often covered with glass.'],
    ['winter', 'The season between fall and spring.'],
    ['wolf', 'A wild relative of the dog that often lives in a pack.'],
    ['xylophone', 'An instrument with wooden bars you tap to play notes.']
  ],
  [
    ['yak', 'A shaggy animal with horns that lives in high mountains.'],
    ['yarn', 'A long strand of fibers used for knitting.'],
    ['zebra', 'A wild animal like a horse with black and white stripes.'],
    ['zipper', 'A fastener with two rows of teeth joined by a slider.']
  ]
];
