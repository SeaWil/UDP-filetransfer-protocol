import time
import application as a
import socket
import math


def client(file_path, serv_ip, serv_port, win_size):
    """Def:
    Description:
    This function initiates a three-way handshake with a server. It then adjusts it´s sending window based receiver
    window value. Upon established connection it initiates a reliable DRTP transfer protocol over UDP. The client
    times out after 400ms of no response during the establishment phase
    Arguments:
        file_path (str) : the path to the file (image) to be sent to the server
        serv_ip (str) : the ip address of the server
        serv_port (int) : the port number of the server
        win_size (int) : the size of the clients initial sending window. May be adjusted based on flow control
    Returns:
        None. After established connection it initiates the DRTP transfer function.
    """
    # Preparing socket client side
    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.settimeout(0.4)  # setting timeout to 400ms, if there´s no socket activity
    seq_nmb = 0  # initiating sequence number
    serv_addr = (serv_ip, serv_port)

    ''' -- ESTABLISH CONNECTION -- '''
    print("Connection Establishment Phase:\n")
    # Send SYN
    packet = a.create_packet(seq_nmb, 0, a.SYN_FLAG, 0, b'')
    sock.sendto(packet, serv_addr)
    print("SYN packet is sent")

    try:
        # Recieves a packet and parses the header and flags
        packet, serv_addr = sock.recvfrom(1024)
        seq_nmb_rec, ack_nmb, flags, serv_win_size, _ = a.unpack_packet(packet)
        dat, syn, ack, fin = a.parsing_flags(flags)

        # Checks for correct server response (SYN-ACK)
        if syn and ack:
            print("SYN-ACK packet is received")
            # Adjusts the window size to the minimum of the two sizes
            if serv_win_size < win_size:
                win_size = serv_win_size

            # Returns an ack
            packet = a.create_packet(seq_nmb, seq_nmb_rec, a.ACK_FLAG, win_size, b"")
            sock.sendto(packet, serv_addr)
            print("ACK packet is sent\nConnection established\n")

            # Start data transfer
            transfer_data(sock, serv_addr, packet, file_path)  # Separate function for personal preference (order)

    except socket.timeout:
        print("RTO occured during establishment fase, closing.. \n")
        sock.close()  # Close socket if connection isn´t established


def transfer_data(sock, serv_addr, packet, file_path):
    """Def:
    Description:
    This function handles tje data transfer phase of the DRTP protocol, using a GBN (Go-Back-N) method. It takes in the
    ACK packet sent from the client to extraxt synchronization information (sequence, ack numbers and window size)
    then begins sending the file in 992 byte parts.
    It maintains a sliding window of unacknowledged packets. If no ACK packet is received within a given timeout (400ms)
    all packets that have not previously been acknowledged are assumed to be lost are retransmitted.
    After all data has been sent and acknowledged, it initiates connection teardown with the receiver by using a two-way
    handshake. Once the handshake is complete the socket is closed and program is exited. If no FIN ACK is received
    the server waits a second before retrying 4 more times.
    Arguments:
        sock (socket) : the socket object of the server/receiver
        serv_addr (tuple) : the ip address of the server/receiver
        packet (bytes) : the ACK packet sent from the client, containing synchronization information
        file_path (str) : the path to the file (image) to be transferred to the server
    Returns:
        None. After successful transfer and transfer teardown the socket is closed.
    """
    # Parsing continued values and initiating variables
    seq_nmb, ack_nmb, _, win_size, _ = a.unpack_packet(packet)  # importing from ack packet from Client
    seq_nmb += 1  # incrementing sequal number for the first data packet
    unack = seq_nmb  # earliest unacknowledged packet
    sliding_win = []  # initiating sliding window

    sent = False

    sock.settimeout(0.4)  # setting timout for transfer, if the correct ack isn´t received

    # Converting file to bytes and storing in file_data
    with open(file_path, "rb") as f:
        file_data = f.read()
        # Calculate amount of packets, by deviding total amount of bytes by 992 (message size)
        total_packets = math.ceil(len(file_data) / 992)  # rounding up to ensure leftover data also gets sent

        ''' -- DATA TRANSFER -- '''
        print("Data transfer:\n")
        while unack <= total_packets:  # Loop until all data packets are acknowledged
            # -- SENDING PACKETS FROM CURRENT WINDOW -- #
            while seq_nmb < (unack + win_size) and seq_nmb <= total_packets:
                # partitioning file_data into data packets of 992 bytes
                data_start = (seq_nmb - 1) * 992
                data_end = data_start + 992
                data = file_data[data_start:data_end]

                # Checking for duplicates
                if seq_nmb in sliding_win:
                    sliding_win.remove(seq_nmb)

                # packaging data and update window
                packet = a.create_packet(seq_nmb, ack_nmb, a.DAT_FLAG, 0, data)
                sliding_win.append(seq_nmb)

                # sending data and incrementing sequence number
                sock.sendto(packet, serv_addr)
                print(f"{a.timestamp} -- packet with seq = {seq_nmb} is sent, sliding window = {sliding_win}")
                seq_nmb += 1

            # -- WAIT FOR ACKS -- #
            try:
                # extracts and parses header and flags
                packet, _ = sock.recvfrom(1024)
                seq_nmb_rec, ack_nmb, flags, _, _ = a.unpack_packet(packet)
                dat, syn, ack, fin = a.parsing_flags(flags)

                # increment "unack" and slide window if ack is received
                if ack and ack_nmb == unack:
                    print(f"{a.timestamp} -- ACK for packet {ack_nmb} is received")
                    # Slide window
                    while unack <= ack_nmb:  # moves 'unack' to the first unacknowledged
                        if unack in sliding_win:
                            sliding_win.remove(unack)  # remove acknowledged packet
                        unack += 1

            # If no ACK packet is received within a given timeout, resend current window
            except socket.timeout:
                print("RTO occured")
                seq_nmb = unack  # sets 'seq_nmb' back to the first unacknowledged packet
                # Retransmit entire window
                while seq_nmb in sliding_win:
                    # partitioning file_data into data packets of 992 bytes
                    data_start = (seq_nmb - 1) * 992
                    data_end = data_start + 992
                    data = file_data[data_start:data_end]

                    # packaging data and update window
                    packet = a.create_packet(seq_nmb, ack_nmb, a.DAT_FLAG, 0, data)

                    # sending and incrementing sequence number
                    sock.sendto(packet, serv_addr)
                    print(f"{a.timestamp} -- retransmitting packet with seq = {seq_nmb}")
                    seq_nmb += 1
                continue
        print("DATA Finished\n")

        ''' -- CONNECTION TEARDOWN -- '''
        print("Connection Teardown:\n")
        ack_received = False
        attempts = 5  # Number of attempts before forcefully closing
        dropped = False  # For discussion #5 - dropping FIN-ACK

        # loop to wait for FIN-ACK and ensure the receiver gets FIN, with maximum 5 tries before it closes anyway
        while not ack_received and attempts > 0:
            # create and send FIN header
            packet = a.create_packet(seq_nmb, seq_nmb_rec, a.FIN_FLAG, 0, b'')
            sock.sendto(packet, serv_addr)
            print("FIN packet is sent")

            # Wait for FIN-ACK
            try:
                # extract ack number, flags and parsing flags
                packet, _ = sock.recvfrom(1024)
                _, ack_nmb, flags, _, _ = a.unpack_packet(packet)
                dat, syn, ack, fin = a.parsing_flags(flags)

                # Discussion #5 - FIN-ACK is lost
                '''if fin and ack:
                    print(f"Dropped FIN-ACK: {dropped}")
                    continue'''

                # close if FIN-ACK recieved
                if fin and ack:
                    print("FINAL ACK is recieved\nConnection Closes")
                    socket.close(0)
                    exit(0)

            except socket.timeout:
                print(f"{a.timestamp} -- Timeout waiting for FIN-ACK. Remaining attempts: {attempts}\n")
                time.sleep(1)  # wait 1 second before attempting again
                attempts -= 1  # reduces attempts for every timeout
                continue
        # Error print to show server did not return FINA-ACK
        if attempts == 0:
            print(f"{a.timestamp} -- No FIN-ACK received\nConnection Closes forcefully")  # printing error before close
    return
