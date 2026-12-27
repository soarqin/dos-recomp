package org.dosports.player;

import org.libsdl.app.SDLActivity;

public class GameActivity extends SDLActivity {
    @Override
    protected String[] getArguments() {
        if (BuildConfig.DEBUG && getIntent().getBooleanExtra("replay", false)) {
            return new String[] {"--replay"};
        }
        return super.getArguments();
    }
}
