#import <ScreenSaver/ScreenSaver.h>
#import <AVFoundation/AVFoundation.h>
#import <QuartzCore/QuartzCore.h>

// Let Core Media drive the video clock. The ScreenSaver timer never seeks or
// redraws a frame, so it cannot interrupt the cadence at a loop boundary.
@interface SAKPrecisionContinuousView : ScreenSaverView
@property(nonatomic,strong) AVQueuePlayer *queue;
@property(nonatomic,strong) AVPlayerLooper *looper;
@property(nonatomic,strong) AVPlayerLayer *video;
@property(nonatomic,strong) NSImage *poster;
@property(nonatomic) BOOL sleeping;
@end

@implementation SAKPrecisionContinuousView

- (instancetype)initWithFrame:(NSRect)frame isPreview:(BOOL)preview {
    self = [super initWithFrame:frame isPreview:preview];
    if (self) {
        self.animationTimeInterval = 1.0;
        NSBundle *bundle = [NSBundle bundleForClass:SAKPrecisionContinuousView.class];
        _poster = [[NSImage alloc] initWithContentsOfURL:[bundle URLForResource:@"poster" withExtension:@"jpg"]];
        self.wantsLayer = YES;
        self.layer.backgroundColor = NSColor.blackColor.CGColor;
        self.layer.contentsGravity = kCAGravityResizeAspect;
        self.layer.contents = (__bridge id)[_poster CGImageForProposedRect:NULL context:nil hints:nil];
        _video = [AVPlayerLayer playerLayerWithPlayer:nil];
        _video.videoGravity = AVLayerVideoGravityResizeAspect;
        _video.frame = self.bounds;
        _video.autoresizingMask = kCALayerWidthSizable | kCALayerHeightSizable;
        [self.layer addSublayer:_video];
        NSNotificationCenter *workspace = NSWorkspace.sharedWorkspace.notificationCenter;
        [workspace addObserver:self selector:@selector(screenSleep:) name:NSWorkspaceScreensDidSleepNotification object:nil];
        [workspace addObserver:self selector:@selector(screenWake:) name:NSWorkspaceScreensDidWakeNotification object:nil];
        if (!preview) {
            [NSDistributedNotificationCenter.defaultCenter addObserver:self selector:@selector(saverStopping:) name:@"com.apple.screensaver.willstop" object:nil];
        }
    }
    return self;
}

- (void)viewDidChangeBackingProperties {
    [super viewDidChangeBackingProperties];
    [self setNeedsLayout:YES];
}

- (void)layout {
    [super layout];
    [CATransaction begin];
    [CATransaction setDisableActions:YES];
    CGFloat density = self.window ? self.window.backingScaleFactor : NSScreen.mainScreen.backingScaleFactor;
    if (density > 0) self.video.contentsScale = density;
    self.video.frame = self.bounds;
    [CATransaction commit];
}

- (void)playIfNeeded {
    if (self.queue || self.sleeping) return;
    NSURL *url = [[NSBundle bundleForClass:SAKPrecisionContinuousView.class] URLForResource:@"Loop" withExtension:@"mp4"];
    if (!url) return;
    // Keep one presentation clock and layer active over many 10 s cycles.
    // All edits reference the same local track; no copies of the video data.
    AVURLAsset *source = [AVURLAsset URLAssetWithURL:url options:nil];
    AVMutableComposition *sequence = [AVMutableComposition composition];
    AVMutableCompositionTrack *track = [sequence addMutableTrackWithMediaType:AVMediaTypeVideo preferredTrackID:kCMPersistentTrackID_Invalid];
#pragma clang diagnostic push
#pragma clang diagnostic ignored "-Wdeprecated-declarations"
    AVAssetTrack *from = [source tracksWithMediaType:AVMediaTypeVideo].firstObject;
#pragma clang diagnostic pop
    BOOL assembled = (from != nil && track != nil);
    CMTime period = CMTimeMake(600,60);
    for (int i=0; i<60 && assembled; ++i) {
        assembled = [track insertTimeRange:CMTimeRangeMake(kCMTimeZero,period)
                                  ofTrack:from atTime:CMTimeMultiply(period,i) error:nil];
    }
    AVPlayerItem *item = [AVPlayerItem playerItemWithAsset:(assembled ? (AVAsset *)sequence : source)];
    self.queue = [[AVQueuePlayer alloc] init];
    self.queue.muted = YES;
    self.queue.preventsDisplaySleepDuringVideoPlayback = NO;
    self.looper = [AVPlayerLooper playerLooperWithPlayer:self.queue templateItem:item];
    self.video.player = self.queue;
    [self.queue play];
}

- (void)clearPlayer {
    [self.queue pause];
    self.video.player = nil;
    [self.looper disableLooping];
    [self.queue removeAllItems];
    self.looper = nil;
    self.queue = nil;
}

- (void)startAnimation {
    if (!self.isAnimating) [super startAnimation];
    [self playIfNeeded];
}

- (void)stopAnimation {
    [self clearPlayer];
    if (self.isAnimating) [super stopAnimation];
}

- (void)viewDidMoveToWindow {
    [super viewDidMoveToWindow];
    if (!self.window) [self clearPlayer];
    else if (self.isAnimating) [self playIfNeeded];
}

- (void)screenSleep:(NSNotification *)notification {
    self.sleeping = YES;
    [self clearPlayer];
}

- (void)screenWake:(NSNotification *)notification {
    self.sleeping = NO;
    if (self.isAnimating && self.window) [self playIfNeeded];
}

- (void)saverStopping:(NSNotification *)notification {
    [self stopAnimation];
}

- (void)dealloc {
    [NSWorkspace.sharedWorkspace.notificationCenter removeObserver:self];
    [NSDistributedNotificationCenter.defaultCenter removeObserver:self];
    [_queue pause];
    [_looper disableLooping];
}

- (void)animateOneFrame {}
- (BOOL)hasConfigureSheet { return NO; }
@end
