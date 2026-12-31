#pragma once

// Starts connecting in the background, and reconnects by itself if the connection drops.
void wifi_begin();
bool wifi_connected();
