#import <ScreenSaver/ScreenSaver.h>
#import <AVFoundation/AVFoundation.h>
#import <QuartzCore/QuartzCore.h>
#include <math.h>

static void run(double s) {
    NSDate *date = [NSDate dateWithTimeIntervalSinceNow:s];
    do { @autoreleasepool {
      [[NSRunLoop mainRunLoop] runMode:NSDefaultRunLoopMode beforeDate:date];
    } } while ([date timeIntervalSinceNow]>0);
}

int main(int argc, char **argv) {
  @autoreleasepool {
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
    [NSApp finishLaunching];
    NSBundle *bundle = [NSBundle bundleWithPath:[NSString stringWithUTF8String:argv[1]]];
    Class cls = bundle.principalClass;
    assert([cls isSubclassOfClass:ScreenSaverView.class]);
    NSRect size = NSMakeRect(0, 0, 640, 360);
    NSWindow *window = [[NSWindow alloc] initWithContentRect:size styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
    for (int mode=0;mode<2;++mode) {
      ScreenSaverView *view = [[cls alloc] initWithFrame:size isPreview:mode==1];
      window.contentView = view;
      [view startAnimation];
      [window displayIfNeeded];
      [CATransaction flush];
      AVPlayerLooper *loops = [view valueForKey:@"looper"];
      AVPlayerLayer *layer = [view valueForKey:@"video"];
      AVQueuePlayer *p = [view valueForKey:@"queue"];
      assert(p.isMuted && !p.preventsDisplaySleepDuringVideoPlayback);
      int count = 0;
      float prev = 0;
      double last = 0, maxGap=0;
      for(int i=0;i<(mode==0?445:18);i++) {
        run(0.05);
        double t = fmod(CMTimeGetSeconds(p.currentTime),10.0);
        if (i%40==10 || t+5<prev || i==17) {
            printf("mode=%d player=%ld loopStatus=%ld frameReady=%d rate=%.1f loops=%ld time=%.3f\n",mode,(long)p.status,(long)loops.status,layer.readyForDisplay,p.rate,(long)loops.loopCount,t);
            fflush(stdout);
        }
        if (t+5<prev) count++;
        if (i>10 && t!=prev && last>0) maxGap = fmax(maxGap,CACurrentMediaTime()-last);
        if (t!=prev) last=CACurrentMediaTime();
        prev=t;
      }
      printf("end mode=%d loops=%d maxObservedInterval=%.3f ready=%d\n",mode,count,maxGap,layer.readyForDisplay);
      if (p.status!=AVPlayerStatusReadyToPlay || !layer.readyForDisplay || (mode==0 && count<2)) return 2;
      [view stopAnimation]; assert(layer.player==nil && !p.rate && !view.isAnimating);
      [view startAnimation]; run(0.65);
      assert(layer.player && layer.player!=p && CMTimeGetSeconds(layer.player.currentTime)>0);
      [view stopAnimation]; window.contentView=nil;
    }
    puts("PASS: load, play, wrap, preview, release, restart");
  }
  return 0;
}
