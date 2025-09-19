<h1> README</h1>
    <p>This application can run in both <strong>server</strong> and <strong>client</strong> mode using default or custom 
inputs for IP, port. Additionally there is an input option for dropping a packet for server, and window size for client.
<strong>File input is non optional for client</strong></p>

<h3>Server</h3>
<p><strong>Using default IP (10.0.1.2) and port (8088):</strong></p>
<pre>python3 application.py -s</pre>

<p><strong>Using custom options:</strong></p>
<pre>python3 application.py -s -i &lt;server_ip&gt; -p &lt;port&gt; -d &lt;seq_to_drop&gt;</pre>
<br>                                              
<h3>Client</h3>
<p><strong>Using default IP (10.0.1.2) and port (8088):</strong></p>
<pre>python3 application.py -c -f Photo.jpg</pre>

<p><strong>Using custom options:</strong></p>
<pre>python3 application.py -c -f Photo.jpg -i &lt;server_ip&gt; -p &lt;port&gt; -w &lt;window_size&gt;</pre>
<br>

<h3> -- OPTIONS --</h3>

| flag | long flag | input required             | type      | Description                                              |
|------|-----------|----------------------------|-----------|----------------------------------------------------------|
| -s   | --server  | Yes                        | (boolean) | enable the server mode                                   |
| -c   | --client  | Yes                        | (boolean) | 	enable the client mode                                  |
| -f   | --file    | Yes                        | string    | allows you to choose the jpg file                        |
| -i   | --ip      | No, defaulted              | string    | input servers ip, default 10.0.1.2                       |
| -p   | --port    | No, defaulted              | integer   | servers port number in [1024, 65535], <br/>default: 8088 |
| -w   | --window  | No, defaulted              | int	      | sliding window size, default: 3                          |
| -d   | --discard | No, optional functionality | int       | sequence number for packet to be dropped                 |
                                          																		