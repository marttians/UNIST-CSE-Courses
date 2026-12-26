/* You cannot modify this file */
#ifndef RESERVATION_H
#define RESERVATION_H

#include <iostream>
#include <string>
#include <exception>

class Reservation {
protected:
    std::string name;
    int resv_id;
    std::string date;
    std::string origin;
    std::string destination;

public:
    // Constructor
    Reservation(const std::string& name, int resv_id, const std::string& date,
                const std::string& origin, const std::string& destination);
    
    // Destructor
    virtual ~Reservation();
    
    // Pure virtual function
    virtual void getInfo() const = 0;
    
    // Operator overloading
    bool operator==(const Reservation& other) const;
    bool operator<(const Reservation& other) const;
    bool operator>(const Reservation& other) const;
    bool operator<=(const Reservation& other) const;
    bool operator>=(const Reservation& other) const;
};

class BusReservation : public Reservation {
private:
    std::string bus_no;
    std::string seat;
    int rest_stops_count;

public:
    // Constructor
    BusReservation(const std::string& name, int resv_id, const std::string& date,
                   const std::string& origin, const std::string& destination,
                   const std::string& bus_no, const std::string& seat, int rest_stops_count);
    
    // Destructor
    ~BusReservation();
    
    // Override virtual function
    void getInfo() const override;
};

class TrainReservation : public Reservation {
private:
    std::string train_no;
    int car;
    std::string seat;
    std::string seat_class;

public:
    TrainReservation(const std::string& name, int resv_id, const std::string& date,
                     const std::string& origin, const std::string& destination,
                     const std::string& train_no, int car, const std::string& seat,
                     const std::string& seat_class);    
    ~TrainReservation();
    
    void getInfo() const override;
    
    bool operator<(const TrainReservation& other) const;
    bool operator>(const TrainReservation& other) const;
    bool operator<=(const TrainReservation& other) const;
    bool operator>=(const TrainReservation& other) const;
};

class FlightReservation : public Reservation {
private:
    std::string flight_no;
    std::string class_type;
    std::string seat;
    bool meal_service;

public:
    FlightReservation(const std::string& name, int resv_id, const std::string& date,
                      const std::string& origin, const std::string& destination,
                      const std::string& flight_no, const std::string& class_type,
                      const std::string& seat, bool meal_service);
    ~FlightReservation();
    
    void getInfo() const override;
    
    bool operator<(const FlightReservation& other) const;
    bool operator>(const FlightReservation& other) const;
    bool operator<=(const FlightReservation& other) const;
    bool operator>=(const FlightReservation& other) const;
};

#endif