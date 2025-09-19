import application as a
import socket
import time


def server(serv_addr, port, drop_nmb):  # gets port and address from args input ('drop_nmb' is optional for discussion)
    """Def:
    This function listens for incoming requests and reliably establishes a connection using a three way handshake. It
    then initiates a UDP based DRTP protocol for receiving incoming file transfer, which can optionally drop a packet.
    This function also calculates throughput. The server will timeout after vein idle for over 60 seconds
    Arguments:
        serv_addr (string): IP address of the UDP server
        port (int): Port number of the UDP server
        drop_nmb (int): the sequence number of a datapacket to be dropped
    Returns:
        None. Prints throughput and reconverts image back to jpg and stores it as output_image.jpg.
    """
    win_size = 15  # "A server then responds with a reciever window value of 15"

    # preparing the UDP socket
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)  # creating socket
    sock.bind((serv_addr, port))  # binding socket
    #sock.settimeout(60)  # timeout after 1 minute without activity (to improve robustness)
    seq_nmb = 0  # initiate own sequence number, instead of ISN

    while True:
        try:
            ''' -- Establish Connection -- '''
            # recieve packet and senders addr
            packet, sender_addr = sock.recvfrom(1024)
            # unpacks packet and header fields
            seq_nmb_rec, _, flags, _, _ = a.unpack_packet(packet)  # stores flags, and seq_num to synchronize
            ack_nmb = seq_nmb_rec  # Synchronize seq numbers

            # Handling flags
            dat, syn, ack, fin = a.parsing_flags(flags)  # parsing flags from received packet
            if syn:  # Checking for SYN to initiate connection
                print("SYN packet is received")
                # Returning a SYN ACK and acknowledge senders sequence number and send receiver window
                packet = a.create_packet(seq_nmb, ack_nmb, a.SYN_FLAG | a.ACK_FLAG, win_size, b'')  # SYN ACK
                sock.sendto(packet, sender_addr)
                print("SYN-ACK packet is sent")

            if ack:  # Checking for ack to start receiving transfer
                print("ACK packet is received")
                start_time = time.time()  # starting timer
                end_time, received_data = receive_transfer(sock, seq_nmb, seq_nmb_rec, drop_nmb)  # Start receiving data

                # Calculate throughput (bytes/time) and print
                throughput = (len(received_data) * 8 / (end_time - start_time)) / 10 ** 6
                print(f"The throughput is {throughput:.2f} Mbps\n")

                convert_image_back(received_data)  # convert back to png

                # When transfer is completed the socket is closed and program exited
                print("Connection closes")
                socket.close(1)
                exit(200)

        except KeyboardInterrupt:  # prevent traceback print, ensure socket is closed properly
            sock.close()
            exit(404)


def receive_transfer(sock, seq_nmb, seq_nmb_rec, drop_nmb):
    """
    Description:
    This function receives a stream of datapackets using a custom DRTP proctocol over UDP, handles sequencing, acks,
    optional packet drop and terminates connection uppon FIN flag. It also includes a timeout and retry in case of
    15 seconds data inactivity. As an extra precaution to not timeout early, it will retry 4 before closing and exiting.
    Arguments:
        sock (socket): socket object to receive data from sender
        seq_nmb (int): the servers current sequence number
        seq_nmb_rec (int): the current sequence number received from sender, used for acks
        drop_nmb (int): the sequence number of a datapacket to be dropped
    Returns:
        received_data: the received data from sender
        end_time: the end time of receiving data
        If the transfer stops for 15 seconds, four times the program exits, assuming the sender failed
    """
    print("Connection established")
    received_data = bytearray()  # initiate bytearray to store receved dat
    expect_seq_nmb = seq_nmb_rec + 1  # initiate expected sequence number based on received sequence number
    dropped = False  # For discussion #3

    # Stop waiting for more data after a total of 60 seconds without socket activity
    attempts = 4  # Setting a max amount of timeouts to prevent program becoming unresponsive
    sock.settimeout(15)  # timeout after 15 seconds of no activity

    ''' -- RECEIVE DATA TRANSFER -- '''
    while attempts > 0:
        try:
            # Receives packet, unpacks content and parses flags
            packet, sender_addr = sock.recvfrom(1024)
            seq_nmb_rec, ack_nmb, flags, _, data = a.unpack_packet(packet)
            dat, syn, ack, fin = a.parsing_flags(flags)

            # Drop packet, once
            if seq_nmb_rec == drop_nmb and not dropped:
                dropped = True
                continue

            # Checks for FIN flag to escape loop -- END TRANSFER
            if fin:
                end_time = time.time()  # stopping timer
                print("\nFIN packet is received")
                # Returning fin ack
                packet = a.create_packet(seq_nmb, seq_nmb_rec, a.ACK_FLAG | a.FIN_FLAG, 0, b"")
                sock.sendto(packet, sender_addr)
                print("FIN ACK packet is sent\n")
                sock.close()
                break

            # Checks that it´s data and the correct packet by sequence number
            if dat and seq_nmb_rec == expect_seq_nmb:
                print(f'{a.timestamp} -- packet {seq_nmb_rec} is received')
                received_data.extend(data)  # add data to array of received data
                expect_seq_nmb += 1  # increment the expected seq number

                # Return ack with the last received sequence number
                print(f"{a.timestamp} -- sending ack for the received {expect_seq_nmb - 1}")
                packet = a.create_packet(seq_nmb, seq_nmb_rec, a.ACK_FLAG, 0, b'')
                sock.sendto(packet, sender_addr)

            else:
                # The DRTP receiver does not acknowledge anything and disregards the packets
                print(f"{a.timestamp} -- out-of-order packet {seq_nmb_rec} is received")

        except socket.timeout:  # If socket times out (15s), reduce number of attempts and retry
            print(f"{a.timestamp} -- Server transmission timeout, retrying {attempts} times")
            attempts -= 1  # reduces number of retries
            continue

    # if transfer is exited due to no packets received. Print error, close socket and exit program
    if attempts == 0:
        print(f"No new data received, last received sequence number is ({seq_nmb_rec}). Closing the socket")
        sock.close()
        exit(404)
    return end_time, received_data  # returning received data transfer


def convert_image_back(received_data):
    """Def:
    Description:
    Converts image back to jpg and prints filename for received image
    Arguments:
        received_data: the received data from sender
    Returns:
        None, prints image filename
        """
    with open('output_image.jpg', 'wb') as f:
        f.write(received_data)

    print("Image saved as 'output_image.jpg'")
