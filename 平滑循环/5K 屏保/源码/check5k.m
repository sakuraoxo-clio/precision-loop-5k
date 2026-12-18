// Probe the screen saver's AVQueuePlayer in an offscreen Retina window.
// Sample the actual decoded buffers, including transitions between queue items.
#import <ScreenSaver/ScreenSaver.h>
#import <AVFoundation/AVFoundation.h>
#import <QuartzCore/QuartzCore.h>
#include <math.h>
static void pump(double s) {
  NSDate *end=[NSDate dateWithTimeIntervalSinceNow:s];
  do { @autoreleasepool { [NSRunLoop.mainRunLoop runMode:NSDefaultRunLoopMode beforeDate:end]; } }
  while ([end timeIntervalSinceNow]>0);
}
int main(int argc, char **argv) {
  @autoreleasepool {
    assert(argc>=2);
    const int n=argc>2?atoi(argv[2]):600;
    const int rounds=argc>3?atoi(argv[3]):3;
    [NSApplication sharedApplication];
    [NSApp setActivationPolicy:NSApplicationActivationPolicyProhibited];
    [NSApp finishLaunching];
    NSBundle *b=[NSBundle bundleWithPath:[NSString stringWithUTF8String:argv[1]]];
    Class viewClass=b.principalClass;
    assert([viewClass isSubclassOfClass:ScreenSaverView.class]);
    NSRect rect=NSMakeRect(0,0,2560,1440);
    NSWindow *win=[[NSWindow alloc] initWithContentRect:rect styleMask:NSWindowStyleMaskBorderless backing:NSBackingStoreBuffered defer:NO];
    ScreenSaverView *v=[[viewClass alloc] initWithFrame:rect isPreview:NO];
    win.contentView=v;
    __block int stalls=0;
    id obs=[NSNotificationCenter.defaultCenter addObserverForName:AVPlayerItemPlaybackStalledNotification object:nil queue:nil usingBlock:^(NSNotification *note){stalls++;}];
    [v startAnimation]; [v layoutSubtreeIfNeeded]; [win displayIfNeeded]; [CATransaction flush];
    AVPlayerLooper *looper=[v valueForKey:@"looper"];
    AVQueuePlayer *player=[v valueForKey:@"queue"];
    AVPlayerLayer *layer=[v valueForKey:@"video"];
    assert(player.isMuted && !player.preventsDisplaySleepDuringVideoPlayback);
    NSMapTable *taps=[NSMapTable strongToStrongObjectsMapTable];
    double start=CACurrentMediaTime(),first=0,last=0,largest=0,worstPoll=0,prevPoll=0;
    int wraps=0,got=0,prev=-1,missing=0,waits=0,backward=0;
    while(CACurrentMediaTime()-start < (double)(n*rounds)/60+4) {
      @autoreleasepool {
        for (AVPlayerItem *item in looper.loopingPlayerItems) {
          if ([taps objectForKey:item]) continue;
          AVPlayerItemVideoOutput *tap=[[AVPlayerItemVideoOutput alloc] initWithPixelBufferAttributes:nil];
          [item addOutput:tap]; [taps setObject:tap forKey:item];
        }
        pump(.002);
        double now=CACurrentMediaTime();
        if (prevPoll>0) worstPoll=fmax(worstPoll,now-prevPoll);
        prevPoll=now;
        if (got>1 && player.timeControlStatus==AVPlayerTimeControlStatusWaitingToPlayAtSpecifiedRate)waits++;
        AVPlayerItemVideoOutput *out=[taps objectForKey:player.currentItem];
        if (!out) continue;
        CMTime when=[out itemTimeForHostTime:now], stamp=kCMTimeInvalid;
        if (!CMTIME_IS_NUMERIC(when) || ![out hasNewPixelBufferForItemTime:when]) continue;
        CVPixelBufferRef frame=[out copyPixelBufferForItemTime:when itemTimeForDisplay:&stamp];
        if(!frame)continue;
        size_t width=CVPixelBufferGetWidth(frame),height=CVPixelBufferGetHeight(frame);
        CVPixelBufferRelease(frame);
        if(!CMTIME_IS_NUMERIC(stamp))continue;
        int idx=(int)llround(CMTimeGetSeconds(stamp)*60);
        idx %= n; if(idx==prev)continue;
        if (!first) {
           first=now;
           printf("trackSeconds=%.3f\n",CMTimeGetSeconds(player.currentItem.duration)); printf("decoded=%zux%zu backing=%.1f scale=%.1f ready=%d startIndex=%d\n",width,height,win.backingScaleFactor,layer.contentsScale,layer.readyForDisplay,idx);
           assert(width==5120 && height==2880);
        }
        if(last) {
          double gap=(now-last)*1000;
          if(got>3) largest=fmax(gap,largest);
          int step=idx-prev;
          if (step<-(n/2)) {
             step+=n; ++wraps;
             printf("boundary=%d previous=%d next=%d interval=%.2fms relativeTime=%.4fs\n",wraps,prev,idx,gap,now-first);
             fflush(stdout);
          }
          if(step>1)missing+=step-1;
          if(step<0)backward++;
          if(step!=1 && missing<20)printf("irregular %d -> %d observed gap %.2fms\n",prev,idx,gap);
        }
        prev=idx;got++;last=now;
        if(wraps>=rounds && idx>=12)break;
      }
    }
    printf("loops=%d observedBuffers=%d skippedIndices=%d backwards=%d stalls=%d waitingSamples=%d maxIntervalMs=%.2f maxPollMs=%.2f elapsed=%.4f ready=%d\n",wraps,got,missing,backward,stalls,waits,largest,worstPoll*1000,last-first,layer.readyForDisplay);
    BOOL ok=wraps>=rounds && !stalls && player.status==AVPlayerStatusReadyToPlay && layer.readyForDisplay;
    [NSNotificationCenter.defaultCenter removeObserver:obs];
    [v stopAnimation]; assert(layer.player==nil && !player.rate && !v.isAnimating);
    win.contentView=nil;
    return ok?0:2;
  }
}
