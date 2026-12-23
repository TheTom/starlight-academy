'use strict';

// The challenge book groups four neighboring pages under each letter pair.
// Some entries have extra meanings for the sentence challenge.
window.dictionaryChallenge = {
  "pages": [
    [
      ["car", "A road vehicle with room for a few people."],
      ["card", "A stiff piece of paper with a greeting.", "One piece of a deck used in games.", "A small pass that shows who you are."],
      ["cardboard", "Thick paper used to make boxes."],
      ["cardinal", "A songbird with a crest on its head."],
      ["care", "To look after someone or something."]
    ],
    [
      ["careful", "Taking time to avoid a mistake."],
      ["careless", "Paying too little attention."],
      ["cargo", "Goods carried by a truck, plane or ship."],
      ["carpet", "A thick covering for a floor."],
      ["carrot", "A root often eaten as a crunchy snack."]
    ],
    [
      ["carry", "To hold something and take it along."],
      ["cart", "A small vehicle for moving things."],
      ["carton", "A box often used for milk or eggs."],
      ["cartoon", "A funny drawing or an animated story."],
      ["carve", "To cut a shape into something."]
    ],
    [
      ["case", "A box or cover that protects something.", "A mystery to be solved.", "The capital or small form of a letter."],
      ["cash", "Money in bills or coins."],
      ["castle", "A large building with strong walls for protection."],
      ["cat", "A small pet with soft paws and whiskers."],
      ["catch", "To grab something that is moving."]
    ],
    [
      ["flag", "A piece of cloth used as a symbol or signal."],
      ["flake", "A tiny flat piece of something."],
      ["flame", "The bright part of a fire."],
      ["flash", "A quick burst of light."],
      ["flat", "Smooth and level.", "Out of air, like a tire with a hole.", "A home in a larger building, also called an apartment."]
    ],
    [
      ["flavor", "The way food or a drink tastes."],
      ["flea", "A tiny insect that jumps and bites."],
      ["fleet", "A group of ships."],
      ["flight", "A trip through the air."],
      ["flip", "To turn something over quickly."]
    ],
    [
      ["float", "To stay on top of a liquid.", "A decorated platform in a parade.", "A drink with ice cream in it."],
      ["flock", "A group of birds or sheep."],
      ["flood", "Water that covers land that is usually dry."],
      ["floor", "The surface you walk on inside a room."],
      ["flour", "A powder made by grinding grain."]
    ],
    [
      ["flow", "To move along like water in a stream."],
      ["flower", "The part of a plant that can make seeds."],
      ["fluff", "Light, soft bits of fiber."],
      ["flute", "A musical instrument played by blowing air."],
      ["fly", "To move through the air with wings."]
    ],
    [
      ["shade", "A cool area out of the sun.", "A light or dark form of a color.", "A cover you can pull down over a window."],
      ["shadow", "A dark shape made when something blocks light."],
      ["shake", "To move back and forth quickly."],
      ["shape", "The outline or form of something."],
      ["share", "To let someone use or have part of something."]
    ],
    [
      ["shark", "A fish with a skeleton made of cartilage."],
      ["sharp", "Having a thin edge that cuts easily."],
      ["sheep", "A farm animal that grows wool."],
      ["sheet", "A large, thin piece of cloth or paper."],
      ["shelf", "A flat board that holds things."]
    ],
    [
      ["shell", "The hard covering of some animals."],
      ["shine", "To give off or reflect light."],
      ["ship", "A big boat for people or goods."],
      ["shirt", "Clothing that covers your upper body."],
      ["shoe", "A covering for your foot."]
    ],
    [
      ["shop", "A place where people buy things."],
      ["short", "Small in length or height."],
      ["show", "A performance for an audience.", "To teach by giving an example.", "To let someone see something."],
      ["shower", "A short fall of rain."],
      ["shut", "To close something."]
    ],
    [
      ["stack", "A neat pile of things."],
      ["stage", "A platform where performers stand.", "One part of a process.", "To put on a performance."],
      ["stair", "A single step in a staircase."],
      ["stamp", "A small label that pays for sending mail."],
      ["stand", "To be on your feet."]
    ],
    [
      ["star", "A hot ball of gas in space.", "A shape with points.", "A leading performer in a show."],
      ["starfish", "A sea animal with arms shaped like a star."],
      ["start", "To begin."],
      ["state", "One part of a country with its own government."],
      ["station", "A place where trains make stops."]
    ],
    [
      ["stay", "To remain in one place."],
      ["steam", "Water that has turned into a gas."],
      ["steel", "A strong metal made mostly from iron."],
      ["steep", "Rising or dropping sharply."],
      ["step", "A movement made by lifting and placing a foot."]
    ],
    [
      ["stick", "A small piece of wood.", "To attach something.", "A long piece of equipment used in hockey."],
      ["still", "Without moving."],
      ["stone", "A small piece of rock."],
      ["stop", "To come to a halt."],
      ["store", "A place that sells things."]
    ]
  ],
  "contexts": {
    "card": [
      ["I picked a card from the deck and got a queen.", 1, "A deck and a queen go together in a game."],
      ["The librarian checked my photo on my library card.", 2, "The photo helps the librarian know who you are."]
    ],
    "case": [
      ["The detective solved the case of the missing bike.", 1, "What kind of puzzle would a detective solve?"],
      ["Put your glasses in the case so they stay safe.", 0, "Look for something that protects your glasses."]
    ],
    "flat": [
      ["A nail poked my bike tire and now it is flat.", 1, "What escapes from a tire with a hole?"],
      ["Our cousins live in a flat in London.", 2, "Look for a place where someone could live."]
    ],
    "float": [
      ["We waved from a float in the parade.", 1, "Find something you could ride in a parade."],
      ["My scoop of vanilla melted in my root beer float.", 2, "What might come with a straw and a spoon?"]
    ],
    "shade": [
      ["I mixed in white paint to make a paler shade of blue.", 1, "The words “paint” and “blue” tell us what changed."],
      ["I pulled the shade down to block the light.", 2, "What can you pull down over a window?"]
    ],
    "show": [
      ["Will you show me how to tie my skates?", 1, "The speaker wants to learn a skill."],
      ["The dancers bowed at the end of the show.", 0, "Think about why dancers bow for a crowd."]
    ],
    "stage": [
      ["A caterpillar is one stage in a butterfly’s life.", 1, "Think about the steps from egg to butterfly."],
      ["The actors walked onto the stage.", 0, "Where do the actors stand?"]
    ],
    "star": [
      ["The star of the movie signed my ticket.", 2, "Which meaning could be a person?"],
      ["I cut a five-pointed star out of paper.", 1, "What do the five points make?"]
    ],
    "stick": [
      ["Please stick the label on the jar.", 1, "What should you do with the label?"],
      ["She pushed the puck with her stick.", 2, "Which sport uses a puck?"]
    ]
  }
};
