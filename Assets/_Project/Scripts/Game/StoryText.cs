using System.Collections.Generic;
using Nightpost.Core;

namespace Nightpost.Game
{
    /// <summary>Card text that stands in for cutscenes until the vertical slice. Original to this game.</summary>
    public static class StoryText
    {
        static readonly Dictionary<string, string> Cards = new Dictionary<string, string>
        {
            ["M01"] = "The funicular lets you off and climbs away empty. There are four letters in your satchel, all postmarked tonight. The town they are for has been under the reservoir since 1961.",
            ["M02"] = "A carbide lamp hangs on the brakeman's hook, already warm. Someone has scratched a line into the wall beside it. Then another. Then four more, crossed through.",
            ["M03"] = "The telephone rings until you lift it. \"Exchange,\" says a tired voice. \"Odile. You are the first post in a long time. If you hear chalk, love, stand still and put out your light.\"",
            ["M04"] = "He stands under the sorting clock with his back to you, very tall, marking a slate. He is counting windows. When he reaches yours he stops, wipes the slate clean, and starts again.",
            ["M05"] = "Corin reads his letter up in the branches. \"It is from my sister. She says she got out.\" He folds it small. \"The trees flowered that night too. In October. We should have known.\"",
            ["M06"] = "Wenna will not cross without three lamps lit. \"One for whoever goes, one for whoever stays, one so he can see we are not hiding.\" She gives you the rest of her oil.",
            ["M07"] = "Tobit does not open the letter. \"Father shut the sluice because the ledger told him to. Everyone accounted for, it said. He signed it.\" Behind him, the wheel begins to turn the wrong way.",
            ["M08"] = "The halt is gone. The rails run up into the hill and stop, as neatly as a sentence. In the winding house a telephone is ringing. End of Part One.",
            ["M09"] = "Sister Hale puts the tuning fork to the wall and lets you listen. Under the stone, hundreds of people are quietly saying numbers. \"They built him to be sure nobody was left behind,\" she says. \"He is still not sure.\"",
            ["M10"] = "Bas reads his letter through the steam, twice, laughing the second time. \"All these years I thought I left the tap on.\" He goes on wiping the same tile.",
            ["M11"] = "Odile's chair is empty and the headset is warm. Every line on the board is lit. Her voice comes out of all of them. \"I stayed to ring round, love. I rang everyone. One house never answered.\"",
            ["M12"] = "The last envelope has no address, only a name, and the name is yours. The child who lived in that house was carried out asleep on the last car up. Nobody told the ledger.",
            ["M13"] = "The gate is weeping. The Tallyman sets his slate down in front of you, one stroke short, and holds out the chalk. The ledger lies open beside him."
        };

        public static string Of(string id) => Cards[id];

        public static string Of(Ending e)
        {
            switch (e)
            {
                case Ending.Delivered: return "You read every name, and after each one somebody answers. You say your own last. He makes the final stroke, looks at it for a long time, and takes off his hat. In the morning the reservoir is flat and bright, and four letters come back to your office, signed for.";
                case Ending.Miscounted: return "The ledger burns quickly. He watches the pages go, and then looks at his empty hands. You get out. Some nights since, on quiet streets, you have heard chalk, and it always begins again from one.";
                default: return "The water comes back at half past three, exactly on time. He counts you in with the rest. In the spring, a new carrier steps off the last car with a letter in her satchel. It is addressed to you.";
            }
        }
    }
}
