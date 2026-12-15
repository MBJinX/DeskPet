using System;
using System.IO;
using System.Linq;
using System.Security.Cryptography;

namespace PixelJinx {
    // Exercise the production WPF window after Loaded. Never read or write
    // the user's preferences, and never depend on simulated mouse input.
    sealed partial class Daily {
        static void Require(bool ok,string message){
            if(!ok) throw new InvalidDataException(message);
        }
        string PixelHash(){
            var bytes=new byte[buffer.Length*4];
            Buffer.BlockCopy(buffer,0,bytes,0,bytes.Length);
            using(var sha=SHA256.Create())
                return BitConverter.ToString(sha.ComputeHash(bytes)).Replace("-","").ToLowerInvariant();
        }
        internal void CheckPlayer(){
            timer.Stop();
            Require(window!=IntPtr.Zero && IsLoaded && IsVisible,"The WPF surface did not open");
            Require(book.size==160 && book.fps==48,"Unexpected animation format");
            int clips=0, exchanges=0, poses=0;
            var looks=book.Looks();
            foreach(string id in looks){
                skin=book.skins[id]; pref.Look=id;
                Begin(new Step(skin.home)); Draw(0);
                Require(buffer.Any(p=>p!=0),"Blank home pose: "+id);
                if(id=="clove")Console.WriteLine("Clove-BGRA "+PixelHash());
                menu.Show(new System.Drawing.Point(walkArea.Left+8,walkArea.Top+8));
                Require(menu.Items.Count>3,"Empty menu: "+id);
                menu.Close();
                foreach(var row in skin.clips){
                    Clip clip=row.Value;
                    using(var stream=Open(clip.file))Require(stream.Length>0,clip.file);
                    if(clip.kind!="transition")Require(MenuCels.Get(clip.file)!=null,"Missing menu image: "+clip.file);
                    // Traverse the real rendering path for each command, including
                    // card poses, flight paths and out-of-bounds particle layers.
                    Begin(new Step(row.Key)); Draw(clip.thumb);
                    Require(buffer.Any(p=>p!=0),"Blank keyframe: "+clip.file);
                    if(clip.kind=="pose")poses++;
                    clips++;
                }
                foreach(string target in looks.Where(k=>k!=id)){
                    var swap=book.Change(id,target,skin.home,book.skins[target].home);
                    Require(swap!=null,"Missing exchange: "+id+" / "+target);
                    using(var stream=Open(swap.Effect.file))Require(stream.Length>0,swap.Effect.file);
                    exchanges++;
                }
                Console.WriteLine("Checked "+id+" ("+skin.clips.Count+" clips)");
            }
            Require(exchanges==book.swaps.Count,"Wrong exchange count");
            Console.WriteLine("DeskPet OK: "+looks.Length+" looks, "+poses+" poses, "+clips+" clips, "+exchanges+" exchanges");
        }
    }
}
